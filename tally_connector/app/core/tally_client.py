"""Tally XML Server Client"""

import httpx
from typing import Dict, List, Optional, Any
from datetime import datetime
import xml.etree.ElementTree as ET
from tenacity import retry, stop_after_attempt, wait_exponential
from app.utils.logger import logger
from app.config import settings


class TallyClient:
    """Client for communicating with Tally XML Server"""
    
    def __init__(self):
        self.host = settings.tally.host
        self.port = settings.tally.port
        self.company = settings.tally.company
        self.timeout = 300  # 5 minutes timeout for large data requests
        self.base_url = f"http://{self.host}:{self.port}"
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def send_request(self, xml_payload: str) -> str:
        """Send XML request to Tally"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.base_url,
                    content=xml_payload.encode('utf-8'),
                    headers={
                        'Content-Type': 'text/xml;charset=utf-8',
                        'Content-Length': str(len(xml_payload.encode('utf-8')))
                    }
                )
                response.raise_for_status()
                return response.text
        except httpx.ConnectError:
            logger.error(f"Cannot connect to Tally at {self.base_url}")
            raise ConnectionError(f"Cannot connect to Tally. Ensure Tally is running and XML server is enabled on port {self.port}")
        except httpx.TimeoutException:
            logger.error(f"Tally request timeout after {self.timeout} seconds")
            raise TimeoutError(f"Tally request timed out after {self.timeout} seconds")
        except Exception as e:
            logger.error(f"Error sending request to Tally: {str(e)}")
            raise
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to Tally"""
        xml_payload = """<?xml version="1.0" encoding="utf-8"?>
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Data</TYPE>
                <ID>CompaniesList</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVEXPORTFORMAT>ASCII (Comma Delimited)</SVEXPORTFORMAT>
                    </STATICVARIABLES>
                    <TDL>
                        <TDLMESSAGE>
                            <REPORT NAME="CompaniesList">
                                <FORMS>CompaniesForm</FORMS>
                            </REPORT>
                            <FORM NAME="CompaniesForm">
                                <PARTS>CompaniesPart</PARTS>
                            </FORM>
                            <PART NAME="CompaniesPart">
                                <LINES>CompaniesLine</LINES>
                                <REPEAT>CompaniesLine : CompanyCollection</REPEAT>
                                <SCROLLED>Vertical</SCROLLED>
                            </PART>
                            <LINE NAME="CompaniesLine">
                                <FIELDS>CompanyName</FIELDS>
                            </LINE>
                            <FIELD NAME="CompanyName">
                                <SET>$Name</SET>
                            </FIELD>
                            <COLLECTION NAME="CompanyCollection">
                                <TYPE>Company</TYPE>
                            </COLLECTION>
                        </TDLMESSAGE>
                    </TDL>
                </DESC>
            </BODY>
        </ENVELOPE>"""
        
        try:
            response = await self.send_request(xml_payload)
            return {
                "connected": True,
                "host": self.host,
                "port": self.port,
                "message": "Successfully connected to Tally"
            }
        except Exception as e:
            return {
                "connected": False,
                "host": self.host,
                "port": self.port,
                "error": str(e)
            }
    
    async def get_companies(self) -> List[str]:
        """Get list of available companies in Tally"""
        xml_payload = """<?xml version="1.0" encoding="utf-8"?>
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Data</TYPE>
                <ID>CompaniesList</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVEXPORTFORMAT>XML (Data Interchange)</SVEXPORTFORMAT>
                    </STATICVARIABLES>
                    <TDL>
                        <TDLMESSAGE>
                            <REPORT NAME="CompaniesList">
                                <FORMS>CompaniesForm</FORMS>
                            </REPORT>
                            <FORM NAME="CompaniesForm">
                                <PARTS>CompaniesPart</PARTS>
                            </FORM>
                            <PART NAME="CompaniesPart">
                                <LINES>CompaniesLine</LINES>
                                <REPEAT>CompaniesLine : CompanyCollection</REPEAT>
                                <SCROLLED>Vertical</SCROLLED>
                            </PART>
                            <LINE NAME="CompaniesLine">
                                <FIELDS>F01,F02,F03</FIELDS>
                            </LINE>
                            <FIELD NAME="F01">
                                <SET>$Name</SET>
                                <XMLTAG>NAME</XMLTAG>
                            </FIELD>
                            <FIELD NAME="F02">
                                <SET>$BooksFrom</SET>
                                <XMLTAG>BOOKSFROM</XMLTAG>
                            </FIELD>
                            <FIELD NAME="F03">
                                <SET>$Guid</SET>
                                <XMLTAG>GUID</XMLTAG>
                            </FIELD>
                            <COLLECTION NAME="CompanyCollection">
                                <TYPE>Company</TYPE>
                            </COLLECTION>
                        </TDLMESSAGE>
                    </TDL>
                </DESC>
            </BODY>
        </ENVELOPE>"""
        
        try:
            response = await self.send_request(xml_payload)
            companies = self._parse_companies_response(response)
            return companies
        except Exception as e:
            logger.error(f"Error fetching companies: {str(e)}")
            raise
    
    async def get_current_company_info(self) -> Dict[str, Any]:
        """Get current active company information"""
        xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Data</TYPE>
                <ID>CompanyInfo</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVEXPORTFORMAT>ASCII (Comma Delimited)</SVEXPORTFORMAT>
                        {'<SVCURRENTCOMPANY>' + self._escape_xml(self.company) + '</SVCURRENTCOMPANY>' if self.company else ''}
                    </STATICVARIABLES>
                    <TDL>
                        <TDLMESSAGE>
                            <REPORT NAME="CompanyInfo">
                                <FORMS>CompanyInfoForm</FORMS>
                            </REPORT>
                            <FORM NAME="CompanyInfoForm">
                                <PARTS>CompanyInfoPart</PARTS>
                            </FORM>
                            <PART NAME="CompanyInfoPart">
                                <LINES>CompanyInfoLine</LINES>
                                <REPEAT>CompanyInfoLine : CompanyCollection</REPEAT>
                                <SCROLLED>Vertical</SCROLLED>
                            </PART>
                            <LINE NAME="CompanyInfoLine">
                                <FIELDS>FldGuid,FldName,FldBooksFrom,FldLastVoucherDate,FldLastAlterIdMaster,FldLastAlterIdTransaction</FIELDS>
                            </LINE>
                            <FIELD NAME="FldGuid">
                                <SET>$Guid</SET>
                            </FIELD>
                            <FIELD NAME="FldName">
                                <SET>$Name</SET>
                            </FIELD>
                            <FIELD NAME="FldBooksFrom">
                                <SET>$$PyrlYYYYMMDDFormat:$BooksFrom:"-"</SET>
                            </FIELD>
                            <FIELD NAME="FldLastVoucherDate">
                                <SET>$$PyrlYYYYMMDDFormat:$LastVoucherDate:"-"</SET>
                            </FIELD>
                            <FIELD NAME="FldLastAlterIdMaster">
                                <SET>$AltMstId</SET>
                            </FIELD>
                            <FIELD NAME="FldLastAlterIdTransaction">
                                <SET>$AltVchId</SET>
                            </FIELD>
                            <COLLECTION NAME="CompanyCollection">
                                <TYPE>Company</TYPE>
                                <FILTER>FilterActiveCompany</FILTER>
                            </COLLECTION>
                            <SYSTEM TYPE="Formulae" NAME="FilterActiveCompany">
                                $$IsEqual:{'##SVCurrentCompany' if not self.company else '"' + self._escape_xml(self.company) + '"'}:$Name
                            </SYSTEM>
                        </TDLMESSAGE>
                    </TDL>
                </DESC>
            </BODY>
        </ENVELOPE>"""
        
        try:
            response = await self.send_request(xml_payload)
            return self._parse_company_info(response)
        except Exception as e:
            logger.error(f"Error fetching company info: {str(e)}")
            raise
    
    async def get_alter_ids(self) -> Dict[str, int]:
        """Get current AlterID for master and transaction data"""
        xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Data</TYPE>
                <ID>AlterIds</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVEXPORTFORMAT>ASCII (Comma Delimited)</SVEXPORTFORMAT>
                        {'<SVCURRENTCOMPANY>' + self._escape_xml(self.company) + '</SVCURRENTCOMPANY>' if self.company else ''}
                    </STATICVARIABLES>
                    <TDL>
                        <TDLMESSAGE>
                            <REPORT NAME="AlterIds">
                                <FORMS>AlterIdForm</FORMS>
                            </REPORT>
                            <FORM NAME="AlterIdForm">
                                <PARTS>AlterIdPart</PARTS>
                            </FORM>
                            <PART NAME="AlterIdPart">
                                <LINES>AlterIdLine</LINES>
                                <REPEAT>AlterIdLine : CompanyCollection</REPEAT>
                                <SCROLLED>Vertical</SCROLLED>
                            </PART>
                            <LINE NAME="AlterIdLine">
                                <FIELDS>FldAlterMaster,FldAlterTransaction</FIELDS>
                            </LINE>
                            <FIELD NAME="FldAlterMaster">
                                <SET>$AltMstId</SET>
                            </FIELD>
                            <FIELD NAME="FldAlterTransaction">
                                <SET>$AltVchId</SET>
                            </FIELD>
                            <COLLECTION NAME="CompanyCollection">
                                <TYPE>Company</TYPE>
                                <FILTER>FilterActiveCompany</FILTER>
                            </COLLECTION>
                            <SYSTEM TYPE="Formulae" NAME="FilterActiveCompany">
                                $$IsEqual:{'##SVCurrentCompany' if not self.company else '"' + self._escape_xml(self.company) + '"'}:$Name
                            </SYSTEM>
                        </TDLMESSAGE>
                    </TDL>
                </DESC>
            </BODY>
        </ENVELOPE>"""
        
        try:
            response = await self.send_request(xml_payload)
            lines = response.strip().split('\n')
            if lines and ',' in lines[0]:
                parts = lines[0].split(',')
                return {
                    "master": int(parts[0]) if parts[0].isdigit() else 0,
                    "transaction": int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
                }
            return {"master": 0, "transaction": 0}
        except Exception as e:
            logger.error(f"Error fetching AlterIDs: {str(e)}")
            raise
    
    async def fetch_table_data(self, xml_query: str) -> str:
        """Fetch table data using TDL XML query"""
        try:
            response = await self.send_request(xml_query)
            return self._process_tdl_output(response)
        except Exception as e:
            logger.error(f"Error fetching table data: {str(e)}")
            raise
    
    def _escape_xml(self, text: str) -> str:
        """Escape special XML characters"""
        if not text:
            return ""
        return (text
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&apos;"))
    
    def _parse_companies_response(self, xml_response: str) -> List[str]:
        """Parse companies list from XML response"""
        companies = []
        try:
            # Remove envelope tags
            xml_response = xml_response.replace('<ENVELOPE>', '').replace('</ENVELOPE>', '')
            # Parse XML
            lines = xml_response.strip().split('\n')
            for line in lines:
                if '<NAME>' in line and '</NAME>' in line:
                    company = line[line.find('<NAME>') + 6:line.find('</NAME>')]
                    companies.append(company)
        except Exception as e:
            logger.error(f"Error parsing companies response: {str(e)}")
        return companies
    
    def _parse_company_info(self, response: str) -> Dict[str, Any]:
        """Parse company information from response"""
        try:
            lines = response.strip().split('\n')
            if lines and ',' in lines[0]:
                parts = [p.strip('"') for p in lines[0].split(',')]
                if len(parts) >= 6:
                    return {
                        "guid": parts[0],
                        "name": parts[1],
                        "books_from": parts[2],
                        "last_voucher_date": parts[3],
                        "alter_id_master": int(parts[4]) if parts[4].isdigit() else 0,
                        "alter_id_transaction": int(parts[5]) if parts[5].isdigit() else 0
                    }
        except Exception as e:
            logger.error(f"Error parsing company info: {str(e)}")
        return {}
    
    def _process_tdl_output(self, output: str) -> str:
        """Process TDL output to clean CSV format"""
        # For CSV format, just clean up basic formatting
        lines = []
        for line in output.split('\n'):
            line = line.strip()
            # Skip empty lines and envelope tags
            if line and not line.startswith('<') and not line.startswith('<!--'):
                # Fix CSV format - add missing quote at beginning and ensure proper ending
                if line and not line.startswith('"') and '","' in line:
                    line = '"' + line
                # Remove trailing comma if present
                if line.endswith(','):
                    line = line[:-1]
                if line:
                    lines.append(line)
        
        return '\n'.join(lines)