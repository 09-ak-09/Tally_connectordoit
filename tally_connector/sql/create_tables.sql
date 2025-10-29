-- Tally PostgreSQL Connector Database Schema
-- Version: 1.0.0

-- Configuration table
CREATE TABLE IF NOT EXISTS config (
    name VARCHAR(64) NOT NULL PRIMARY KEY,
    value VARCHAR(1024)
);

-- Master Tables

-- Groups (Chart of Accounts)
CREATE TABLE IF NOT EXISTS mst_group (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    parent VARCHAR(1024) NOT NULL DEFAULT '',
    _parent VARCHAR(64) NOT NULL DEFAULT '',
    primary_group VARCHAR(1024) NOT NULL DEFAULT '',
    is_revenue SMALLINT,
    is_deemedpositive SMALLINT,
    is_reserved SMALLINT,
    affects_gross_profit SMALLINT,
    sort_position INT
);

-- Ledgers (Accounts)
CREATE TABLE IF NOT EXISTS mst_ledger (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    parent VARCHAR(1024) NOT NULL DEFAULT '',
    _parent VARCHAR(64) NOT NULL DEFAULT '',
    alias VARCHAR(256) NOT NULL DEFAULT '',
    description VARCHAR(64) NOT NULL DEFAULT '',
    notes VARCHAR(64) NOT NULL DEFAULT '',
    is_revenue SMALLINT,
    is_deemedpositive SMALLINT,
    opening_balance DECIMAL(17,2) DEFAULT 0,
    closing_balance DECIMAL(17,2) DEFAULT 0,
    mailing_name VARCHAR(256) NOT NULL DEFAULT '',
    mailing_address VARCHAR(1024) NOT NULL DEFAULT '',
    mailing_state VARCHAR(256) NOT NULL DEFAULT '',
    mailing_country VARCHAR(256) NOT NULL DEFAULT '',
    mailing_pincode VARCHAR(64) NOT NULL DEFAULT '',
    email VARCHAR(256) NOT NULL DEFAULT '',
    it_pan VARCHAR(64) NOT NULL DEFAULT '',
    gstn VARCHAR(64) NOT NULL DEFAULT '',
    gst_registration_type VARCHAR(64) NOT NULL DEFAULT '',
    gst_supply_type VARCHAR(64) NOT NULL DEFAULT '',
    gst_duty_head VARCHAR(16) NOT NULL DEFAULT '',
    tax_rate DECIMAL(9,4) DEFAULT 0,
    bank_account_holder VARCHAR(256) NOT NULL DEFAULT '',
    bank_account_number VARCHAR(64) NOT NULL DEFAULT '',
    bank_ifsc VARCHAR(64) NOT NULL DEFAULT '',
    bank_swift VARCHAR(64) NOT NULL DEFAULT '',
    bank_name VARCHAR(64) NOT NULL DEFAULT '',
    bank_branch VARCHAR(64) NOT NULL DEFAULT '',
    bill_credit_period INT NOT NULL DEFAULT 0
);

-- Voucher Types
CREATE TABLE IF NOT EXISTS mst_vouchertype (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    parent VARCHAR(1024) NOT NULL DEFAULT '',
    _parent VARCHAR(64) NOT NULL DEFAULT '',
    numbering_method VARCHAR(64) NOT NULL DEFAULT '',
    is_deemedpositive SMALLINT,
    affects_stock SMALLINT
);

-- Stock Items (Inventory)
CREATE TABLE IF NOT EXISTS mst_stock_item (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    parent VARCHAR(1024) NOT NULL DEFAULT '',
    _parent VARCHAR(64) NOT NULL DEFAULT '',
    category VARCHAR(1024) NOT NULL DEFAULT '',
    _category VARCHAR(64) NOT NULL DEFAULT '',
    alias VARCHAR(256) NOT NULL DEFAULT '',
    description VARCHAR(64) NOT NULL DEFAULT '',
    notes VARCHAR(64) NOT NULL DEFAULT '',
    part_number VARCHAR(256) NOT NULL DEFAULT '',
    uom VARCHAR(32) NOT NULL DEFAULT '',
    _uom VARCHAR(64) NOT NULL DEFAULT '',
    alternate_uom VARCHAR(32) NOT NULL DEFAULT '',
    _alternate_uom VARCHAR(64) NOT NULL DEFAULT '',
    conversion DECIMAL(15,4) NOT NULL DEFAULT 0,
    opening_balance DECIMAL(15,4) DEFAULT 0,
    opening_rate DECIMAL(15,4) DEFAULT 0,
    opening_value DECIMAL(17,2) DEFAULT 0,
    closing_balance DECIMAL(15,4) DEFAULT 0,
    closing_rate DECIMAL(15,4) DEFAULT 0,
    closing_value DECIMAL(17,2) DEFAULT 0,
    costing_method VARCHAR(32) NOT NULL DEFAULT '',
    gst_type_of_supply VARCHAR(32) DEFAULT '',
    gst_hsn_code VARCHAR(64) DEFAULT '',
    gst_hsn_description VARCHAR(256) DEFAULT '',
    gst_rate DECIMAL(9,4) DEFAULT 0,
    gst_taxability VARCHAR(32) DEFAULT ''
);

-- Cost Categories
CREATE TABLE IF NOT EXISTS mst_cost_category (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    allocate_revenue SMALLINT,
    allocate_non_revenue SMALLINT
);

-- Cost Centres
CREATE TABLE IF NOT EXISTS mst_cost_centre (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    name VARCHAR(1024) NOT NULL DEFAULT '',
    parent VARCHAR(1024) NOT NULL DEFAULT '',
    _parent VARCHAR(64) NOT NULL DEFAULT '',
    category VARCHAR(1024) NOT NULL DEFAULT '',
    _category VARCHAR(64) NOT NULL DEFAULT ''
);

-- Transaction Tables

-- Vouchers (Transactions)
CREATE TABLE IF NOT EXISTS trn_voucher (
    guid VARCHAR(64) NOT NULL PRIMARY KEY,
    alterid INT DEFAULT 0,
    date DATE,
    voucher_type_name VARCHAR(256) NOT NULL DEFAULT '',
    _voucher_type_name VARCHAR(64) NOT NULL DEFAULT '',
    voucher_number VARCHAR(256) NOT NULL DEFAULT '',
    reference_number VARCHAR(256) NOT NULL DEFAULT '',
    reference_date DATE,
    narration VARCHAR(2048) NOT NULL DEFAULT '',
    party_name VARCHAR(1024) NOT NULL DEFAULT '',
    _party_name VARCHAR(64) NOT NULL DEFAULT '',
    place_of_supply VARCHAR(256) NOT NULL DEFAULT '',
    is_invoice SMALLINT,
    is_accounting_voucher SMALLINT,
    is_inventory_voucher SMALLINT,
    is_order_voucher SMALLINT
);

-- Accounting Entries
CREATE TABLE IF NOT EXISTS trn_accounting (
    guid VARCHAR(64) NOT NULL,
    ledger_name VARCHAR(1024) NOT NULL DEFAULT '',
    _ledger_name VARCHAR(64) NOT NULL DEFAULT '',
    amount DECIMAL(17,2) DEFAULT 0,
    amount_forex DECIMAL(17,2) DEFAULT 0,
    currency VARCHAR(16) NOT NULL DEFAULT ''
);

-- Inventory Entries
CREATE TABLE IF NOT EXISTS trn_inventory (
    guid VARCHAR(64) NOT NULL,
    stock_item_name VARCHAR(1024) NOT NULL DEFAULT '',
    _stock_item_name VARCHAR(64) NOT NULL DEFAULT '',
    godown_name VARCHAR(256) NOT NULL DEFAULT '',
    _godown_name VARCHAR(64) NOT NULL DEFAULT '',
    quantity DECIMAL(15,4) DEFAULT 0,
    rate DECIMAL(15,4) DEFAULT 0,
    amount DECIMAL(17,2) DEFAULT 0,
    additional_amount DECIMAL(17,2) DEFAULT 0,
    discount_amount DECIMAL(17,2) DEFAULT 0
);

-- Cost Centre Allocations
CREATE TABLE IF NOT EXISTS trn_cost_centre (
    guid VARCHAR(64) NOT NULL,
    ledger_name VARCHAR(1024) NOT NULL DEFAULT '',
    _ledger_name VARCHAR(64) NOT NULL DEFAULT '',
    cost_centre_name VARCHAR(1024) NOT NULL DEFAULT '',
    _cost_centre_name VARCHAR(64) NOT NULL DEFAULT '',
    amount DECIMAL(17,2) DEFAULT 0
);

-- Bill Allocations
CREATE TABLE IF NOT EXISTS trn_bill (
    guid VARCHAR(64) NOT NULL,
    ledger_name VARCHAR(1024) NOT NULL DEFAULT '',
    _ledger_name VARCHAR(64) NOT NULL DEFAULT '',
    bill_type VARCHAR(64) NOT NULL DEFAULT '',
    name VARCHAR(256) NOT NULL DEFAULT '',
    amount DECIMAL(17,2) DEFAULT 0
);

-- Temporary tables for incremental sync
CREATE TABLE IF NOT EXISTS _diff (
    guid VARCHAR(64) NOT NULL,
    alterid INT NOT NULL
);

CREATE TABLE IF NOT EXISTS _delete (
    guid VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS _vchnumber (
    guid VARCHAR(64) NOT NULL,
    voucher_number VARCHAR(256) NOT NULL
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_mst_group_parent ON mst_group(_parent);
CREATE INDEX IF NOT EXISTS idx_mst_ledger_parent ON mst_ledger(_parent);
CREATE INDEX IF NOT EXISTS idx_mst_ledger_alterid ON mst_ledger(alterid);
CREATE INDEX IF NOT EXISTS idx_mst_stock_item_category ON mst_stock_item(_category);
CREATE INDEX IF NOT EXISTS idx_mst_stock_item_alterid ON mst_stock_item(alterid);
CREATE INDEX IF NOT EXISTS idx_trn_voucher_date ON trn_voucher(date);
CREATE INDEX IF NOT EXISTS idx_trn_voucher_type ON trn_voucher(_voucher_type_name);
CREATE INDEX IF NOT EXISTS idx_trn_voucher_party ON trn_voucher(_party_name);
CREATE INDEX IF NOT EXISTS idx_trn_voucher_alterid ON trn_voucher(alterid);
CREATE INDEX IF NOT EXISTS idx_trn_accounting_guid ON trn_accounting(guid);
CREATE INDEX IF NOT EXISTS idx_trn_accounting_ledger ON trn_accounting(_ledger_name);
CREATE INDEX IF NOT EXISTS idx_trn_inventory_guid ON trn_inventory(guid);
CREATE INDEX IF NOT EXISTS idx_trn_inventory_item ON trn_inventory(_stock_item_name);
CREATE INDEX IF NOT EXISTS idx_trn_cost_centre_guid ON trn_cost_centre(guid);
CREATE INDEX IF NOT EXISTS idx_trn_bill_guid ON trn_bill(guid);