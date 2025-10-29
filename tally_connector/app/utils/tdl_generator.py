"""TDL (Tally Definition Language) XML Generator"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from app.models.table_definitions import TableDefinition, FieldType
from app.utils.logger import logger


class TDLGenerator:
    """Generate TDL XML queries for Tally data extraction"""
    
    @staticmethod
    def escape_xml(text: str) -> str:
        """Escape special XML characters"""
        if not text:
            return ""
        return (text
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&apos;"))
    
    @staticmethod
    def format_number(number: int, pattern: str) -> str:
        """Format number with pattern (e.g., 'F00' -> 'F01', 'F02', etc.)"""
        prefix = ''.join([c for c in pattern if not c.isdigit()])
        padding = len([c for c in pattern if c == '0'])
        return f"{prefix}{str(number).zfill(padding)}"
    
    def generate_table_xml(
        self,
        table: TableDefinition,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        company: Optional[str] = None,
        additional_filters: Optional[List[str]] = None
    ) -> str:
        """Generate TDL XML query for a table"""
        
        # Convert dates to Tally format if provided
        if from_date:
            from_date = self._format_date_for_tally(from_date)
        if to_date:
            to_date = self._format_date_for_tally(to_date)
        
        # Build XML header
        xml = self._build_xml_header(from_date, to_date, company)
        
        # Build XML body based on table structure
        xml += self._build_xml_body(table, additional_filters)
        
        # Build XML footer
        xml += self._build_xml_footer()
        
        return xml
    
    def _format_date_for_tally(self, date_str: str) -> str:
        """Convert date string to Tally format (d-MMM-yyyy)"""
        try:
            if date_str == "auto":
                return ""
            
            # Parse date assuming YYYY-MM-DD format
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            # Format to Tally's expected format
            months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", 
                     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            return f"{dt.day}-{months[dt.month-1]}-{dt.year}"
        except Exception as e:
            logger.warning(f"Could not parse date {date_str}: {str(e)}")
            return date_str
    
    def _build_xml_header(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        company: Optional[str] = None
    ) -> str:
        """Build XML header section"""
        xml = """<?xml version="1.0" encoding="utf-8"?>
<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Data</TYPE>
        <ID>TallyConnectorReport</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>ASCII (Comma Delimited)</SVEXPORTFORMAT>"""
        
        if from_date:
            xml += f"\n                <SVFROMDATE>{from_date}</SVFROMDATE>"
        if to_date:
            xml += f"\n                <SVTODATE>{to_date}</SVTODATE>"
        if company:
            xml += f"\n                <SVCURRENTCOMPANY>{self.escape_xml(company)}</SVCURRENTCOMPANY>"
        
        xml += """
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>"""
        
        return xml
    
    def _build_xml_body(
        self,
        table: TableDefinition,
        additional_filters: Optional[List[str]] = None
    ) -> str:
        """Build XML body section with table structure"""
        
        # Start with report definition
        xml = """
                    <REPORT NAME="TallyConnectorReport">
                        <FORMS>MainForm</FORMS>
                    </REPORT>
                    <FORM NAME="MainForm">
                        <PARTS>MainPart01</PARTS>
                    </FORM>"""
        
        # Split collection path into parts
        collection_parts = table.collection.split('.')
        base_collection = collection_parts[0]
        nested_parts = collection_parts[1:] if len(collection_parts) > 1 else []
        
        # Build collection hierarchy
        collections = ["MainCollection"] + nested_parts
        
        # Generate PART definitions
        for i, collection in enumerate(collections):
            part_name = self.format_number(i + 1, "MainPart00")
            line_name = self.format_number(i + 1, "MainLine00")
            xml += f"""
                    <PART NAME="{part_name}">
                        <LINES>{line_name}</LINES>
                        <REPEAT>{line_name} : {collection}</REPEAT>
                        <SCROLLED>Vertical</SCROLLED>
                    </PART>"""
        
        # Generate LINE definitions (except last which contains fields)
        for i in range(len(collections) - 1):
            line_name = self.format_number(i + 1, "MainLine00")
            next_part = self.format_number(i + 2, "MainPart00")
            xml += f"""
                    <LINE NAME="{line_name}">
                        <FIELDS>FldBlank</FIELDS>
                        <EXPLODE>{next_part}</EXPLODE>
                    </LINE>"""
        
        # Generate field LINE
        last_line = self.format_number(len(collections), "MainLine00")
        field_list = ','.join([self.format_number(i + 1, "F00") for i in range(len(table.fields))])
        xml += f"""
                    <LINE NAME="{last_line}">
                        <FIELDS>{field_list}</FIELDS>
                    </LINE>"""
        
        # Generate FIELD definitions
        for i, field_def in enumerate(table.fields):
            field_name = self.format_number(i + 1, "F00")
            xml += self._build_field_xml(field_name, field_def)
        
        # Add blank field
        xml += """
                    <FIELD NAME="FldBlank">
                        <SET>""</SET>
                    </FIELD>"""
        
        # Build main collection
        xml += f"""
                    <COLLECTION NAME="MainCollection">
                        <TYPE>{base_collection}</TYPE>"""
        
        # Add fetch list if specified
        if table.fetch:
            xml += f"""
                        <FETCH>{','.join(table.fetch)}</FETCH>"""
        
        # Add filters
        all_filters = (table.filters or []) + (additional_filters or [])
        if all_filters:
            filter_names = ','.join([self.format_number(i + 1, "Filter00") for i in range(len(all_filters))])
            xml += f"""
                        <FILTER>{filter_names}</FILTER>"""
        
        xml += """
                    </COLLECTION>"""
        
        # Add nested collections for hierarchical data
        for i, nested in enumerate(nested_parts):
            xml += f"""
                    <COLLECTION NAME="{nested}">
                        <TYPE>{nested}</TYPE>
                    </COLLECTION>"""
        
        # Add filter definitions
        if all_filters:
            for i, filter_expr in enumerate(all_filters):
                filter_name = self.format_number(i + 1, "Filter00")
                xml += f"""
                    <SYSTEM TYPE="Formulae" NAME="{filter_name}">{filter_expr}</SYSTEM>"""
        
        return xml
    
    def _build_field_xml(self, field_name: str, field_def) -> str:
        """Build XML for a single field"""
        xml = f"""
                    <FIELD NAME="{field_name}">"""
        
        # Generate SET expression based on field type
        field_expr = field_def.field
        
        # Check if it's a simple field reference or complex expression
        if field_expr.startswith('$') or '(' in field_expr or ':' in field_expr:
            # Complex expression, use as-is
            set_expr = field_expr
        else:
            # Simple field, needs proper formatting based on type
            if field_def.type == FieldType.TEXT:
                set_expr = f"${field_expr}"
            elif field_def.type == FieldType.LOGICAL:
                set_expr = f"if ${field_expr} then 1 else 0"
            elif field_def.type == FieldType.DATE:
                set_expr = f'if $$IsEmpty:${field_expr} then $$StrByCharCode:241 else $$PyrlYYYYMMDDFormat:${field_expr}:"-"'
            elif field_def.type == FieldType.NUMBER:
                set_expr = f'if $$IsEmpty:${field_expr} then "0" else $$String:${field_expr}'
            elif field_def.type == FieldType.AMOUNT:
                set_expr = f'$$StringFindAndReplace:(if $$IsDebit:${field_expr} then -$$NumValue:${field_expr} else $$NumValue:${field_expr}):"(-)":"-"'
            elif field_def.type == FieldType.QUANTITY:
                set_expr = f'$$StringFindAndReplace:(if $$IsInwards:${field_expr} then $$Number:$$String:${field_expr}:"TailUnits" else -$$Number:$$String:${field_expr}:"TailUnits"):"(-)":"-"'
            elif field_def.type == FieldType.RATE:
                set_expr = f'if $$IsEmpty:${field_expr} then 0 else $$Number:${field_expr}'
            else:
                set_expr = f"${field_expr}"
        
        xml += f"""
                        <SET>{set_expr}</SET>
                    </FIELD>"""
        
        return xml
    
    def _build_xml_footer(self) -> str:
        """Build XML footer section"""
        return """
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""