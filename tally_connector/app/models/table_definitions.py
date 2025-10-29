"""Table definitions for Tally data synchronization"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class FieldType(Enum):
    """Field data types"""
    TEXT = "text"
    NUMBER = "number"
    AMOUNT = "amount"
    QUANTITY = "quantity"
    RATE = "rate"
    LOGICAL = "logical"
    DATE = "date"


class TableNature(Enum):
    """Table nature/type"""
    PRIMARY = "Primary"
    DERIVED = "Derived"


@dataclass
class FieldDefinition:
    """Field definition for a table"""
    name: str
    field: str  # TDL field expression
    type: FieldType
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "field": self.field,
            "type": self.type.value
        }


@dataclass
class CascadeOperation:
    """Cascade operation definition"""
    table: str
    field: str


@dataclass
class TableDefinition:
    """Complete table definition"""
    name: str
    collection: str
    nature: TableNature
    fields: List[FieldDefinition]
    fetch: Optional[List[str]] = None
    filters: Optional[List[str]] = None
    cascade_delete: Optional[List[CascadeOperation]] = None
    cascade_update: Optional[List[CascadeOperation]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "name": self.name,
            "collection": self.collection,
            "nature": self.nature.value,
            "fields": [f.to_dict() for f in self.fields]
        }
        if self.fetch:
            result["fetch"] = self.fetch
        if self.filters:
            result["filters"] = self.filters
        if self.cascade_delete:
            result["cascade_delete"] = [{"table": c.table, "field": c.field} for c in self.cascade_delete]
        if self.cascade_update:
            result["cascade_update"] = [{"table": c.table, "field": c.field} for c in self.cascade_update]
        return result


# Master Table Definitions
MASTER_TABLES = [
    TableDefinition(
        name="mst_group",
        collection="Group",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("parent", 'if $$IsEqual:$Parent:$$SysName:Primary then "" else $Parent', FieldType.TEXT),
            FieldDefinition("is_revenue", "IsRevenue", FieldType.LOGICAL),
            FieldDefinition("is_deemedpositive", "IsDeemedPositive", FieldType.LOGICAL),
            FieldDefinition("is_reserved", "IsReserved", FieldType.LOGICAL),
            FieldDefinition("affects_gross_profit", "AffectsGrossProfit", FieldType.LOGICAL),
            FieldDefinition("sort_position", "SortPosition", FieldType.NUMBER),
        ]
    ),
    
    TableDefinition(
        name="mst_ledger",
        collection="Ledger",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("parent", 'if $$IsEqual:$Parent:$$SysName:Primary then "" else $Parent', FieldType.TEXT),
            FieldDefinition("_parent", "_Parent", FieldType.TEXT),
            FieldDefinition("alias", "OnlyAlias", FieldType.TEXT),
            FieldDefinition("description", "Description", FieldType.TEXT),
            FieldDefinition("notes", "Narration", FieldType.TEXT),
            FieldDefinition("is_revenue", "IsRevenue", FieldType.LOGICAL),
            FieldDefinition("is_deemedpositive", "IsDeemedPositive", FieldType.LOGICAL),
            FieldDefinition("opening_balance", "OpeningBalance", FieldType.AMOUNT),
            FieldDefinition("closing_balance", "ClosingBalance", FieldType.AMOUNT),
            FieldDefinition("mailing_name", "MailingName", FieldType.TEXT),
            FieldDefinition("mailing_address", 'if $$IsEmpty:$Address then "" else $$FullList:Address:$Address', FieldType.TEXT),
            FieldDefinition("mailing_state", "LedStateName", FieldType.TEXT),
            FieldDefinition("mailing_country", "CountryName", FieldType.TEXT),
            FieldDefinition("mailing_pincode", "PinCode", FieldType.TEXT),
            FieldDefinition("email", "Email", FieldType.TEXT),
            FieldDefinition("it_pan", "IncomeTaxNumber", FieldType.TEXT),
            FieldDefinition("gstn", 'if $$IsEmpty:$PartyGSTIN then $LedGSTRegDetails[Last].GSTIN else $PartyGSTIN', FieldType.TEXT),
            FieldDefinition("gst_registration_type", 'if $$IsEmpty:$Gstregistrationtype then $LedGSTRegDetails[Last].Gstregistrationtype else $Gstregistrationtype', FieldType.TEXT),
            FieldDefinition("gst_supply_type", "Gsttypeofsupply", FieldType.TEXT),
            FieldDefinition("gst_duty_head", "Gstdutyhead", FieldType.TEXT),
            FieldDefinition("tax_rate", "RateOfTaxCalculation", FieldType.RATE),
            FieldDefinition("bank_account_holder", "BankDetails[First].AccountHolderName", FieldType.TEXT),
            FieldDefinition("bank_account_number", "BankDetails[First].AccountNumber", FieldType.TEXT),
            FieldDefinition("bank_ifsc", "BankDetails[First].IFSCode", FieldType.TEXT),
            FieldDefinition("bank_swift", "BankDetails[First].SwiftCode", FieldType.TEXT),
            FieldDefinition("bank_name", "BankDetails[First].BankName", FieldType.TEXT),
            FieldDefinition("bank_branch", "BankDetails[First].BankBranchName", FieldType.TEXT),
            FieldDefinition("bill_credit_period", "BillCreditPeriod", FieldType.NUMBER),
        ],
        cascade_update=[
            CascadeOperation("trn_voucher", "party_name"),
            CascadeOperation("trn_accounting", "ledger_name"),
            CascadeOperation("trn_cost_centre", "ledger_name"),
            CascadeOperation("trn_bill", "ledger_name"),
        ]
    ),
    
    TableDefinition(
        name="mst_vouchertype",
        collection="VoucherType",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("parent", 'if $$IsEqual:$Parent:$$SysName:Primary then "" else $Parent', FieldType.TEXT),
            FieldDefinition("_parent", "_Parent", FieldType.TEXT),
            FieldDefinition("numbering_method", "NumberingMethod", FieldType.TEXT),
            FieldDefinition("is_deemedpositive", "IsDeemedPositive", FieldType.LOGICAL),
            FieldDefinition("affects_stock", "AffectsStock", FieldType.LOGICAL),
        ],
        cascade_update=[
            CascadeOperation("trn_voucher", "voucher_type_name")
        ]
    ),
    
    TableDefinition(
        name="mst_stock_item",
        collection="StockItem",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("parent", 'if $$IsEqual:$Parent:$$SysName:Primary then "" else $Parent', FieldType.TEXT),
            FieldDefinition("_parent", "_Parent", FieldType.TEXT),
            FieldDefinition("category", "Category", FieldType.TEXT),
            FieldDefinition("_category", "_Category", FieldType.TEXT),
            FieldDefinition("alias", "OnlyAlias", FieldType.TEXT),
            FieldDefinition("description", "Description", FieldType.TEXT),
            FieldDefinition("notes", "Narration", FieldType.TEXT),
            FieldDefinition("part_number", "PartNumber", FieldType.TEXT),
            FieldDefinition("uom", "BaseUnits", FieldType.TEXT),
            FieldDefinition("_uom", "_BaseUnits", FieldType.TEXT),
            FieldDefinition("alternate_uom", "AdditionalUnits", FieldType.TEXT),
            FieldDefinition("_alternate_uom", "_AdditionalUnits", FieldType.TEXT),
            FieldDefinition("conversion", "Conversion", FieldType.NUMBER),
            FieldDefinition("opening_balance", "OpeningBalance", FieldType.QUANTITY),
            FieldDefinition("opening_rate", "OpeningRate", FieldType.RATE),
            FieldDefinition("opening_value", "OpeningValue", FieldType.AMOUNT),
            FieldDefinition("closing_balance", "ClosingBalance", FieldType.QUANTITY),
            FieldDefinition("closing_rate", "ClosingRate", FieldType.RATE),
            FieldDefinition("closing_value", "ClosingValue", FieldType.AMOUNT),
            FieldDefinition("costing_method", "CostingMethod", FieldType.TEXT),
            FieldDefinition("gst_type_of_supply", "GSTTypeOfSupply", FieldType.TEXT),
            FieldDefinition("gst_hsn_code", "GSTDetails[First].HsnCode", FieldType.TEXT),
            FieldDefinition("gst_hsn_description", "GSTDetails[First].HsnDescription", FieldType.TEXT),
            FieldDefinition("gst_rate", "GSTDetails[First].StatewiseDetails[First].RateDetails[Last].GSTRate", FieldType.RATE),
            FieldDefinition("gst_taxability", "GSTDetails[First].Taxability", FieldType.TEXT),
        ],
        cascade_update=[
            CascadeOperation("trn_inventory", "stock_item_name")
        ]
    ),
    
    TableDefinition(
        name="mst_cost_category",
        collection="CostCategory",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("allocate_revenue", "AllocateRevenue", FieldType.LOGICAL),
            FieldDefinition("allocate_non_revenue", "AllocateNonRevenue", FieldType.LOGICAL),
        ]
    ),
    
    TableDefinition(
        name="mst_cost_centre",
        collection="CostCentre",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("parent", 'if $$IsEqual:$Parent:$$SysName:Primary then "" else $Parent', FieldType.TEXT),
            FieldDefinition("_parent", "_Parent", FieldType.TEXT),
            FieldDefinition("category", "Category", FieldType.TEXT),
            FieldDefinition("_category", "_Category", FieldType.TEXT),
        ],
        cascade_update=[
            CascadeOperation("trn_cost_centre", "cost_centre_name")
        ]
    ),
]


# Transaction Table Definitions
TRANSACTION_TABLES = [
    TableDefinition(
        name="trn_voucher",
        collection="Voucher",
        nature=TableNature.PRIMARY,
        fields=[
            FieldDefinition("guid", "Guid", FieldType.TEXT),
            FieldDefinition("alterid", "AlterId", FieldType.NUMBER),
            FieldDefinition("date", "Date", FieldType.DATE),
            FieldDefinition("voucher_type_name", "VoucherTypeName", FieldType.TEXT),
            FieldDefinition("_voucher_type_name", "_VoucherTypeName", FieldType.TEXT),
            FieldDefinition("voucher_number", "VoucherNumber", FieldType.TEXT),
            FieldDefinition("reference_number", "Reference", FieldType.TEXT),
            FieldDefinition("reference_date", "ReferenceDate", FieldType.DATE),
            FieldDefinition("narration", "Narration", FieldType.TEXT),
            FieldDefinition("party_name", "PartyLedgerName", FieldType.TEXT),
            FieldDefinition("_party_name", "_PartyLedgerName", FieldType.TEXT),
            FieldDefinition("place_of_supply", "PlaceOfSupply", FieldType.TEXT),
            FieldDefinition("is_invoice", "IsInvoice", FieldType.LOGICAL),
            FieldDefinition("is_accounting_voucher", "IsAccountingVoucher", FieldType.LOGICAL),
            FieldDefinition("is_inventory_voucher", "IsInventoryVoucher", FieldType.LOGICAL),
            FieldDefinition("is_order_voucher", "IsOrderVoucher", FieldType.LOGICAL),
        ],
        cascade_delete=[
            CascadeOperation("trn_accounting", "guid"),
            CascadeOperation("trn_inventory", "guid"),
            CascadeOperation("trn_cost_centre", "guid"),
            CascadeOperation("trn_bill", "guid"),
        ]
    ),
    
    TableDefinition(
        name="trn_accounting",
        collection="Voucher.AllLedgerEntries",
        nature=TableNature.DERIVED,
        fields=[
            FieldDefinition("guid", "../Guid", FieldType.TEXT),
            FieldDefinition("ledger_name", "LedgerName", FieldType.TEXT),
            FieldDefinition("_ledger_name", "_LedgerName", FieldType.TEXT),
            FieldDefinition("amount", "Amount", FieldType.AMOUNT),
            FieldDefinition("amount_forex", "AmountForex", FieldType.AMOUNT),
            FieldDefinition("currency", "Currency", FieldType.TEXT),
        ]
    ),
    
    TableDefinition(
        name="trn_inventory",
        collection="Voucher.InventoryEntries",
        nature=TableNature.DERIVED,
        fields=[
            FieldDefinition("guid", "../Guid", FieldType.TEXT),
            FieldDefinition("stock_item_name", "StockItemName", FieldType.TEXT),
            FieldDefinition("_stock_item_name", "_StockItemName", FieldType.TEXT),
            FieldDefinition("godown_name", "GodownName", FieldType.TEXT),
            FieldDefinition("_godown_name", "_GodownName", FieldType.TEXT),
            FieldDefinition("quantity", "ActualQuantity", FieldType.QUANTITY),
            FieldDefinition("rate", "Rate", FieldType.RATE),
            FieldDefinition("amount", "Amount", FieldType.AMOUNT),
            FieldDefinition("additional_amount", "AdditionalAmount", FieldType.AMOUNT),
            FieldDefinition("discount_amount", "DiscountAmount", FieldType.AMOUNT),
        ]
    ),
    
    TableDefinition(
        name="trn_cost_centre",
        collection="Voucher.AllLedgerEntries.CategoryAllocations",
        nature=TableNature.DERIVED,
        fields=[
            FieldDefinition("guid", "../../Guid", FieldType.TEXT),
            FieldDefinition("ledger_name", "../LedgerName", FieldType.TEXT),
            FieldDefinition("_ledger_name", "../_LedgerName", FieldType.TEXT),
            FieldDefinition("cost_centre_name", "Name", FieldType.TEXT),
            FieldDefinition("_cost_centre_name", "_Name", FieldType.TEXT),
            FieldDefinition("amount", "Amount", FieldType.AMOUNT),
        ]
    ),
    
    TableDefinition(
        name="trn_bill",
        collection="Voucher.AllLedgerEntries.BillAllocations",
        nature=TableNature.DERIVED,
        fields=[
            FieldDefinition("guid", "../../Guid", FieldType.TEXT),
            FieldDefinition("ledger_name", "../LedgerName", FieldType.TEXT),
            FieldDefinition("_ledger_name", "../_LedgerName", FieldType.TEXT),
            FieldDefinition("bill_type", "BillType", FieldType.TEXT),
            FieldDefinition("name", "Name", FieldType.TEXT),
            FieldDefinition("amount", "Amount", FieldType.AMOUNT),
        ]
    ),
]


def get_all_tables() -> List[TableDefinition]:
    """Get all table definitions"""
    return MASTER_TABLES + TRANSACTION_TABLES


def get_table_by_name(table_name: str) -> Optional[TableDefinition]:
    """Get table definition by name"""
    all_tables = get_all_tables()
    for table in all_tables:
        if table.name == table_name:
            return table
    return None