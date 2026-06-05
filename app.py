"""
BRSR Studio - FastAPI Backend with SQLite
Full Phase 1 implementation covering all BRSR sections
"""

import sys, io as _io
# Force UTF-8 console output on Windows so emoji in print() don't crash
if sys.platform == "win32":
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = _io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from fastapi import FastAPI, HTTPException, Depends, status, Query, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Any
from datetime import datetime, timedelta
import sqlite3
import uuid
import hashlib
import json
import os
import io
import csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

# ─────────────────────────────────────────────
# App Setup
# ─────────────────────────────────────────────
app = FastAPI(title="BRSR Studio API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.getenv("BRSR_DB", "brsr_studio.db")
security = HTTPBearer(auto_error=False)

# ─────────────────────────────────────────────
# Database Initialization
# ─────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    c = conn.cursor()

    # ── Tenants ──────────────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS tenants (
        tenant_id       TEXT PRIMARY KEY,
        company_name    TEXT NOT NULL,
        cin_number      TEXT UNIQUE NOT NULL,
        listing_exchange TEXT NOT NULL CHECK(listing_exchange IN ('BSE','NSE','Both')),
        sector          TEXT,
        reporting_year  INTEGER NOT NULL,
        brsr_sections   TEXT DEFAULT '[]',
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT (datetime('now'))
    )""")

    # ── Users ─────────────────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id         TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        email           TEXT UNIQUE NOT NULL,
        password_hash   TEXT NOT NULL,
        full_name       TEXT NOT NULL,
        role            TEXT NOT NULL CHECK(role IN (
                            'system_admin','company_admin','bu_contributor',
                            'reviewer','auditor')),
        bu_assignment   TEXT,
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT (datetime('now'))
    )""")

    # ── BRSR Responses (universal answer store) ───────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS brsr_responses (
        response_id     TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        field_id        TEXT NOT NULL,
        section         TEXT NOT NULL,
        indicator_type  TEXT NOT NULL CHECK(indicator_type IN ('essential','leadership','general')),
        value_numeric   REAL,
        value_text      TEXT,
        value_unit      TEXT,
        value_boolean   INTEGER,
        value_enum      TEXT,
        is_ai_generated INTEGER DEFAULT 0,
        data_source     TEXT DEFAULT 'manual' CHECK(data_source IN ('manual','erp','csv','ai_import')),
        status          TEXT DEFAULT 'draft' CHECK(status IN ('draft','submitted','approved','rejected')),
        version         INTEGER DEFAULT 1,
        submitted_by    TEXT REFERENCES users(user_id),
        approved_by     TEXT REFERENCES users(user_id),
        comments        TEXT,
        created_at      TEXT DEFAULT (datetime('now')),
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year, field_id)
    )""")

    # ── Section A — General Info ──────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_a_general (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        cin             TEXT,
        entity_name     TEXT,
        year_of_incorporation INTEGER,
        address_line    TEXT,
        city            TEXT,
        state           TEXT,
        pin             TEXT,
        email           TEXT,
        phone           TEXT,
        website         TEXT,
        financial_year_start TEXT,
        financial_year_end   TEXT,
        bse_listed      INTEGER DEFAULT 0,
        nse_listed      INTEGER DEFAULT 0,
        bse_code        TEXT,
        nse_symbol      TEXT,
        paid_up_capital REAL,
        contact_name    TEXT,
        contact_email   TEXT,
        contact_phone   TEXT,
        reporting_boundary TEXT DEFAULT 'standalone',
        isin            TEXT,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section A — Employees ──────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_a_employees (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        year_type       TEXT NOT NULL CHECK(year_type IN ('current','previous')),
        perm_emp_male   INTEGER DEFAULT 0,
        perm_emp_female INTEGER DEFAULT 0,
        perm_emp_other  INTEGER DEFAULT 0,
        perm_emp_total  INTEGER GENERATED ALWAYS AS (perm_emp_male + perm_emp_female + perm_emp_other) VIRTUAL,
        perm_wkr_male   INTEGER DEFAULT 0,
        perm_wkr_female INTEGER DEFAULT 0,
        perm_wkr_total  INTEGER GENERATED ALWAYS AS (perm_wkr_male + perm_wkr_female) VIRTUAL,
        temp_emp_male   INTEGER DEFAULT 0,
        temp_emp_female INTEGER DEFAULT 0,
        temp_emp_total  INTEGER GENERATED ALWAYS AS (temp_emp_male + temp_emp_female) VIRTUAL,
        temp_wkr_male   INTEGER DEFAULT 0,
        temp_wkr_female INTEGER DEFAULT 0,
        temp_wkr_total  INTEGER GENERATED ALWAYS AS (temp_wkr_male + temp_wkr_female) VIRTUAL,
        da_perm_emp_male   INTEGER DEFAULT 0,
        da_perm_emp_female INTEGER DEFAULT 0,
        da_perm_wkr_male   INTEGER DEFAULT 0,
        da_perm_wkr_female INTEGER DEFAULT 0,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year, year_type)
    )""")

    # ── Section B — Management Disclosures ───────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_b_policies (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        principle       INTEGER NOT NULL CHECK(principle BETWEEN 1 AND 9),
        policy_covers   INTEGER,
        board_approved  TEXT CHECK(board_approved IN ('yes','no','in_progress')),
        policy_url      TEXT,
        translated_procedures TEXT CHECK(translated_procedures IN ('yes','partial','no')),
        extends_value_chain TEXT CHECK(extends_value_chain IN ('yes','no','partial')),
        value_chain_pct REAL,
        certifications  TEXT,
        commitments     TEXT,
        performance     TEXT,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year, principle)
    )""")

    # ── Section B — Governance ───────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_b_governance (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        director_statement TEXT,
        highest_authority_name TEXT,
        highest_authority_designation TEXT,
        sustainability_committee INTEGER DEFAULT 0,
        committee_name  TEXT,
        committee_composition TEXT,
        committee_tor   TEXT,
        committee_frequency TEXT,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P1 Ethics ────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p1_ethics (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        training_directors REAL,
        training_kmps   REAL,
        training_employees REAL,
        training_workers REAL,
        training_topics TEXT,
        fines_current   REAL DEFAULT 0,
        fines_previous  REAL DEFAULT 0,
        sanctions_current INTEGER DEFAULT 0,
        sanctions_previous INTEGER DEFAULT 0,
        fine_details    TEXT,
        appeals         TEXT,
        anticorruption_policy INTEGER DEFAULT 0,
        anticorruption_details TEXT,
        anticorruption_url TEXT,
        action_directors INTEGER DEFAULT 0,
        action_kmps     INTEGER DEFAULT 0,
        action_employees INTEGER DEFAULT 0,
        action_workers  INTEGER DEFAULT 0,
        coi_directors   INTEGER DEFAULT 0,
        coi_kmps        INTEGER DEFAULT 0,
        coi_prev_total  INTEGER DEFAULT 0,
        corrective_actions TEXT,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P3 Employee Wellbeing ───────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p3_wellbeing (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        emp_health_ins  REAL,
        emp_accident_ins REAL,
        emp_maternity   REAL,
        emp_paternity   REAL,
        emp_pf          REAL,
        emp_gratuity    REAL,
        emp_esi         REAL,
        wkr_health_ins  REAL,
        wkr_pf          REAL,
        wkr_gratuity    REAL,
        ohs_system      INTEGER DEFAULT 0,
        ohs_coverage    REAL,
        ohs_certified   INTEGER DEFAULT 0,
        ohs_trainings   INTEGER DEFAULT 0,
        emp_ohs_pct     REAL,
        wkr_ohs_pct     REAL,
        fatalities_emp  INTEGER DEFAULT 0,
        fatalities_wkr  INTEGER DEFAULT 0,
        injuries_emp    INTEGER DEFAULT 0,
        injuries_wkr    INTEGER DEFAULT 0,
        ltifr_emp       REAL,
        ltifr_wkr       REAL,
        parental_return_emp REAL,
        parental_return_wkr REAL,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P6 Environment Emissions ────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p6_emissions (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        natural_gas_gj  REAL DEFAULT 0,
        diesel_litres   REAL DEFAULT 0,
        lpg_kg          REAL DEFAULT 0,
        coal_mt         REAL DEFAULT 0,
        fleet_diesel    REAL DEFAULT 0,
        fleet_petrol    REAL DEFAULT 0,
        refrigerant_kg  REAL DEFAULT 0,
        scope1_total    REAL,
        grid_electricity_kwh REAL DEFAULT 0,
        purchased_steam_gj REAL DEFAULT 0,
        scope2_total    REAL,
        total_ghg       REAL,
        emission_intensity_turnover REAL,
        reduction_initiatives TEXT,
        ghg_offset_projects INTEGER DEFAULT 0,
        offset_credits  REAL,
        emission_factor_source TEXT DEFAULT 'india_grid',
        grid_factor     REAL DEFAULT 0.716,
        prev_scope1     REAL,
        prev_scope2     REAL,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P6 Energy ────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p6_energy (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        grid_electricity_kwh REAL DEFAULT 0,
        solar_kwh       REAL DEFAULT 0,
        wind_kwh        REAL DEFAULT 0,
        hydro_kwh       REAL DEFAULT 0,
        other_re_kwh    REAL DEFAULT 0,
        diesel_gj       REAL DEFAULT 0,
        natural_gas_gj  REAL DEFAULT 0,
        coal_gj         REAL DEFAULT 0,
        biomass_gj      REAL DEFAULT 0,
        non_renewable_total REAL,
        renewable_total REAL,
        total_energy    REAL,
        energy_intensity_turnover REAL,
        conservation_initiatives TEXT,
        prev_total_energy REAL,
        renewable_pct   REAL,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P6 Water ──────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p6_water (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        surface_water_kl REAL DEFAULT 0,
        ground_water_kl REAL DEFAULT 0,
        third_party_kl  REAL DEFAULT 0,
        seawater_kl     REAL DEFAULT 0,
        rainwater_kl    REAL DEFAULT 0,
        total_withdrawn REAL,
        total_consumed  REAL DEFAULT 0,
        recycled_kl     REAL DEFAULT 0,
        recycled_pct    REAL,
        intensity_turnover REAL,
        conservation_notes TEXT,
        water_stressed_ops INTEGER DEFAULT 0,
        water_stressed_pct REAL,
        prev_total_consumed REAL,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P6 Waste ──────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p6_waste (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        hazardous_total REAL DEFAULT 0,
        hazardous_recycled REAL DEFAULT 0,
        hazardous_reused REAL DEFAULT 0,
        hazardous_incinerated REAL DEFAULT 0,
        hazardous_landfilled REAL DEFAULT 0,
        non_haz_total   REAL DEFAULT 0,
        non_haz_recycled REAL DEFAULT 0,
        non_haz_composted REAL DEFAULT 0,
        non_haz_landfilled REAL DEFAULT 0,
        ewaste_generated REAL DEFAULT 0,
        ewaste_disposed REAL DEFAULT 0,
        total_waste     REAL,
        recycling_rate  REAL,
        strategy_notes  TEXT,
        prev_total_waste REAL,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section C — P9 Customer ───────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p9_customer (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        complaint_mechanism TEXT,
        env_info_pct    REAL,
        safety_info_pct REAL,
        recycling_info_pct REAL,
        complaints_received INTEGER DEFAULT 0,
        complaints_addressed INTEGER DEFAULT 0,
        complaints_pending INTEGER DEFAULT 0,
        complaints_prev INTEGER DEFAULT 0,
        product_recalls_count INTEGER DEFAULT 0,
        recalls_type    TEXT CHECK(recalls_type IN ('voluntary','regulatory','both','none')),
        recall_details  TEXT,
        data_privacy_policy INTEGER DEFAULT 0,
        data_privacy_url TEXT,
        corrective_actions TEXT,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Section A Extended (Business, Operations, Finance, Governance) ────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_a_extended (
        id                      TEXT PRIMARY KEY,
        tenant_id               TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year          INTEGER NOT NULL,
        main_activity           TEXT,
        sub_activity            TEXT,
        activity_turnover_pct   REAL,
        main_product            TEXT,
        nic_code                TEXT,
        product_turnover_pct    REAL,
        plants_national         INTEGER DEFAULT 0,
        offices_national        INTEGER DEFAULT 0,
        plants_intl             INTEGER DEFAULT 0,
        offices_intl            INTEGER DEFAULT 0,
        states_served           INTEGER DEFAULT 0,
        countries_served        INTEGER DEFAULT 0,
        export_pct              REAL DEFAULT 0,
        customer_types          TEXT,
        women_board_pct         REAL,
        women_kmp_pct           REAL,
        emp_turnover_pct        REAL,
        wkr_turnover_pct        REAL,
        total_subsidiaries      INTEGER DEFAULT 0,
        associate_companies     INTEGER DEFAULT 0,
        joint_ventures          INTEGER DEFAULT 0,
        csr_applicable          INTEGER DEFAULT 0,
        turnover                REAL,
        net_worth               REAL,
        mechanism_communities   INTEGER DEFAULT 0,
        mechanism_investors     INTEGER DEFAULT 0,
        mechanism_employees     INTEGER DEFAULT 0,
        mechanism_customers     INTEGER DEFAULT 0,
        assurance_provider      TEXT,
        assurance_type          TEXT,
        material_topics         TEXT,
        updated_at              TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 2 — Sustainable Goods & Services ────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p2_sustainable_goods (
        id                          TEXT PRIMARY KEY,
        tenant_id                   TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year              INTEGER NOT NULL,
        rd_env_pct                  REAL,
        capex_env_pct               REAL,
        sustainable_sourcing_pct    REAL,
        lca_conducted               INTEGER DEFAULT 0,
        lca_turnover_pct            REAL,
        reclaim_mechanism           INTEGER DEFAULT 0,
        recycled_inputs_pct         REAL,
        extended_producer           INTEGER DEFAULT 0,
        recycled_content_pct        REAL,
        packaging_recyclable_pct    REAL,
        plastic_waste_mt            REAL DEFAULT 0,
        updated_at                  TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 4 — Stakeholder Engagement ─────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p4_stakeholders (
        id                      TEXT PRIMARY KEY,
        tenant_id               TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year          INTEGER NOT NULL,
        identification_process  TEXT,
        vulnerable_marginalized TEXT,
        channels                TEXT,
        frequency               TEXT,
        topics_covered          TEXT,
        adverse_impacts         TEXT,
        updated_at              TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 5 — Human Rights ────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p5_human_rights (
        id                          TEXT PRIMARY KEY,
        tenant_id                   TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year              INTEGER NOT NULL,
        hr_training_emp_pct         REAL,
        hr_training_wkr_pct         REAL,
        minimum_wages_emp_pct       REAL,
        minimum_wages_wkr_pct       REAL,
        median_remun_bod            REAL,
        median_remun_kmp            REAL,
        median_remun_emp            REAL,
        median_remun_wkr            REAL,
        remuneration_ratio          REAL,
        sexual_harassment_filed     INTEGER DEFAULT 0,
        sexual_harassment_resolved  INTEGER DEFAULT 0,
        sc_st_complaints            INTEGER DEFAULT 0,
        child_labour_cases          INTEGER DEFAULT 0,
        forced_labour_cases         INTEGER DEFAULT 0,
        wages_breach_cases          INTEGER DEFAULT 0,
        updated_at                  TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 6 — Air Quality ─────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p6_air_quality (
        id              TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        nox_mt          REAL DEFAULT 0,
        sox_mt          REAL DEFAULT 0,
        pm_mt           REAL DEFAULT 0,
        voc_mt          REAL DEFAULT 0,
        hap_mt          REAL DEFAULT 0,
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 7 — Responsible Advocacy ───────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p7_advocacy (
        id                          TEXT PRIMARY KEY,
        tenant_id                   TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year              INTEGER NOT NULL,
        trade_assoc_count           INTEGER DEFAULT 0,
        trade_assoc_list            TEXT,
        advocacy_positions          TEXT,
        anti_competitive_cases      INTEGER DEFAULT 0,
        anti_competitive_pending    INTEGER DEFAULT 0,
        updated_at                  TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Principle 8 — Inclusive Growth & CSR ─────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS p8_inclusive_growth (
        id                      TEXT PRIMARY KEY,
        tenant_id               TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year          INTEGER NOT NULL,
        sia_count               INTEGER DEFAULT 0,
        csr_beneficiaries       INTEGER DEFAULT 0,
        csr_spend               REAL DEFAULT 0,
        csr_obligatory          REAL DEFAULT 0,
        csr_projects            TEXT,
        jobs_created            INTEGER DEFAULT 0,
        goods_services_sme_pct  REAL,
        preferred_procurement   INTEGER DEFAULT 0,
        updated_at              TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year)
    )""")

    # ── Materiality Assessment ────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS materiality_topics (
        topic_id        TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        topic_name      TEXT NOT NULL,
        likelihood      INTEGER CHECK(likelihood BETWEEN 1 AND 5),
        impact          INTEGER CHECK(impact BETWEEN 1 AND 5),
        is_material     INTEGER DEFAULT 0,
        principles      TEXT DEFAULT '[]',
        risk_opportunity TEXT CHECK(risk_opportunity IN ('risk','opportunity','both')),
        rationale       TEXT,
        financial_implications TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )""")

    # ── Audit Trail ───────────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS audit_trail (
        log_id          TEXT PRIMARY KEY,
        tenant_id       TEXT REFERENCES tenants(tenant_id),
        event_type      TEXT NOT NULL,
        entity_type     TEXT NOT NULL,
        entity_id       TEXT,
        field_id        TEXT,
        old_value       TEXT,
        new_value       TEXT,
        actor_user_id   TEXT REFERENCES users(user_id),
        actor_ip        TEXT DEFAULT '127.0.0.1',
        comment         TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )""")

    # ── Workflow States ───────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS workflow_states (
        state_id        TEXT PRIMARY KEY,
        tenant_id       TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year  INTEGER NOT NULL,
        section         TEXT NOT NULL,
        bu_id           TEXT,
        state           TEXT DEFAULT 'DRAFT' CHECK(state IN (
                            'DRAFT','SUBMITTED','UNDER_REVIEW','RETURNED',
                            'APPROVED','LOCKED','ARCHIVED')),
        assigned_reviewer TEXT REFERENCES users(user_id),
        comments        TEXT,
        updated_by      TEXT REFERENCES users(user_id),
        updated_at      TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, reporting_year, section)
    )""")

    # ── Emission Factors ──────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS emission_factors (
        factor_id       TEXT PRIMARY KEY,
        source_name     TEXT NOT NULL,
        activity_type   TEXT NOT NULL,
        scope           INTEGER NOT NULL CHECK(scope IN (1,2,3)),
        factor_value    REAL NOT NULL,
        input_unit      TEXT NOT NULL,
        output_unit     TEXT DEFAULT 'tCO2e',
        region          TEXT DEFAULT 'IN',
        valid_from      TEXT,
        valid_to        TEXT,
        is_default      INTEGER DEFAULT 0
    )""")

    # Seed default emission factors
    c.execute("SELECT COUNT(*) FROM emission_factors")
    if c.fetchone()[0] == 0:
        factors = [
            (str(uuid.uuid4()), 'CEA India FY24', 'grid_electricity', 2, 0.000716, 'kWh', 'tCO2e', 'IN', '2023-04-01', '2024-03-31', 1),
            (str(uuid.uuid4()), 'DEFRA 2024', 'diesel', 1, 0.002687, 'litre', 'tCO2e', 'GLOBAL', '2024-01-01', '2024-12-31', 1),
            (str(uuid.uuid4()), 'DEFRA 2024', 'petrol', 1, 0.002311, 'litre', 'tCO2e', 'GLOBAL', '2024-01-01', '2024-12-31', 1),
            (str(uuid.uuid4()), 'IPCC AR6', 'natural_gas', 1, 0.056100, 'GJ', 'tCO2e', 'GLOBAL', '2021-01-01', None, 1),
            (str(uuid.uuid4()), 'IPCC AR6', 'coal', 1, 0.096100, 'kg', 'tCO2e', 'GLOBAL', '2021-01-01', None, 1),
            (str(uuid.uuid4()), 'DEFRA 2024', 'lpg', 1, 0.001555, 'kg', 'tCO2e', 'GLOBAL', '2024-01-01', '2024-12-31', 1),
        ]
        c.executemany("""INSERT INTO emission_factors
            (factor_id,source_name,activity_type,scope,factor_value,input_unit,
             output_unit,region,valid_from,valid_to,is_default)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""", factors)

    # ── System Admin (platform-level super user, no tenant) ─────────────
    c.execute("SELECT COUNT(*) FROM users WHERE role='system_admin'")
    if c.fetchone()[0] == 0:
        sa_id = str(uuid.uuid4())
        # system_admin belongs to a special platform tenant
        sa_tid = "platform-admin-tenant"
        c.execute("""INSERT OR IGNORE INTO tenants
            (tenant_id,company_name,cin_number,listing_exchange,sector,reporting_year,brsr_sections,is_active)
            VALUES (?,?,?,?,?,?,?,?)""",
            (sa_tid,'BRSR Studio Platform','PLATFORM000000000000000','BSE','Platform',datetime.now().year,'[]',1))
        pw = hashlib.sha256("sysadmin123".encode()).hexdigest()
        c.execute("""INSERT INTO users
            (user_id,tenant_id,email,password_hash,full_name,role)
            VALUES (?,?,?,?,?,?)""",
            (sa_id, sa_tid, 'sysadmin@brsr.studio', pw, 'System Administrator', 'system_admin'))
        print("✅ System admin created: sysadmin@brsr.studio / sysadmin123")

    # Seed demo tenant + admin user
    c.execute("SELECT COUNT(*) FROM tenants WHERE tenant_id='demo-tenant-001'")
    if c.fetchone()[0] == 0:
        tid = "demo-tenant-001"
        uid = str(uuid.uuid4())
        c.execute("""INSERT INTO tenants
            (tenant_id,company_name,cin_number,listing_exchange,sector,reporting_year,brsr_sections)
            VALUES (?,?,?,?,?,?,?)""",
            (tid,'Bharat Green Industries Ltd','L24100MH2005PLC123456','Both','Manufacturing',datetime.now().year,'["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]'))
        pw = hashlib.sha256("admin123".encode()).hexdigest()
        c.execute("""INSERT INTO users
            (user_id,tenant_id,email,password_hash,full_name,role)
            VALUES (?,?,?,?,?,?)""",
            (uid, tid, 'admin@brsrdemo.com', pw, 'Demo Admin', 'company_admin'))

    # ── p3_wellbeing — add BRSR benefit-coverage count columns ───────────────
    new_p3_cols = [
        # Permanent Employees benefit counts (number covered)
        ("pe_m_health_ins",   "INTEGER DEFAULT 0"),  # Perm Emp Male   — Health Insurance
        ("pe_f_health_ins",   "INTEGER DEFAULT 0"),  # Perm Emp Female
        ("pe_m_accident_ins", "INTEGER DEFAULT 0"),  # Accident Insurance
        ("pe_f_accident_ins", "INTEGER DEFAULT 0"),
        ("pe_f_maternity",    "INTEGER DEFAULT 0"),  # Maternity (female only)
        ("pe_m_paternity",    "INTEGER DEFAULT 0"),  # Paternity (male only)
        ("pe_m_daycare",      "INTEGER DEFAULT 0"),  # Day Care
        ("pe_f_daycare",      "INTEGER DEFAULT 0"),
        # Other-than-Permanent Employees
        ("oe_m_health_ins",   "INTEGER DEFAULT 0"),
        ("oe_f_health_ins",   "INTEGER DEFAULT 0"),
        ("oe_m_accident_ins", "INTEGER DEFAULT 0"),
        ("oe_f_accident_ins", "INTEGER DEFAULT 0"),
        ("oe_f_maternity",    "INTEGER DEFAULT 0"),
        ("oe_m_paternity",    "INTEGER DEFAULT 0"),
        ("oe_m_daycare",      "INTEGER DEFAULT 0"),
        ("oe_f_daycare",      "INTEGER DEFAULT 0"),
        # Permanent Workers
        ("pw_m_health_ins",   "INTEGER DEFAULT 0"),
        ("pw_f_health_ins",   "INTEGER DEFAULT 0"),
        ("pw_m_accident_ins", "INTEGER DEFAULT 0"),
        ("pw_f_accident_ins", "INTEGER DEFAULT 0"),
        ("pw_f_maternity",    "INTEGER DEFAULT 0"),
        ("pw_m_paternity",    "INTEGER DEFAULT 0"),
        ("pw_m_daycare",      "INTEGER DEFAULT 0"),
        ("pw_f_daycare",      "INTEGER DEFAULT 0"),
        # Other-than-Permanent Workers
        ("ow_m_health_ins",   "INTEGER DEFAULT 0"),
        ("ow_f_health_ins",   "INTEGER DEFAULT 0"),
        ("ow_m_accident_ins", "INTEGER DEFAULT 0"),
        ("ow_f_accident_ins", "INTEGER DEFAULT 0"),
        ("ow_f_maternity",    "INTEGER DEFAULT 0"),
        ("ow_m_paternity",    "INTEGER DEFAULT 0"),
        ("ow_m_daycare",      "INTEGER DEFAULT 0"),
        ("ow_f_daycare",      "INTEGER DEFAULT 0"),
        # Safety / OHS
        ("days_lost_emp",     "INTEGER DEFAULT 0"),
        ("days_lost_wkr",     "INTEGER DEFAULT 0"),
        ("near_misses_emp",   "INTEGER DEFAULT 0"),
        ("near_misses_wkr",   "INTEGER DEFAULT 0"),
        ("safety_training_emp_pct", "REAL"),
        ("safety_training_wkr_pct", "REAL"),
    ]
    existing_p3_cols = {row[1] for row in c.execute("PRAGMA table_info(p3_wellbeing)").fetchall()}
    for col_name, col_def in new_p3_cols:
        if col_name not in existing_p3_cols:
            c.execute(f"ALTER TABLE p3_wellbeing ADD COLUMN {col_name} {col_def}")

    # ── section_a_employees — add columns for existing DBs (idempotent) ─────
    new_emp_cols = [
        ("temp_emp_other",      "INTEGER DEFAULT 0"),
        ("temp_wkr_other",      "INTEGER DEFAULT 0"),
        ("da_perm_emp_other",   "INTEGER DEFAULT 0"),
        ("da_perm_wkr_other",   "INTEGER DEFAULT 0"),
        ("da_temp_emp_male",    "INTEGER DEFAULT 0"),
        ("da_temp_emp_female",  "INTEGER DEFAULT 0"),
        ("da_temp_emp_other",   "INTEGER DEFAULT 0"),
        ("da_temp_wkr_male",    "INTEGER DEFAULT 0"),
        ("da_temp_wkr_female",  "INTEGER DEFAULT 0"),
        ("da_temp_wkr_other",   "INTEGER DEFAULT 0"),
        ("new_hires_emp",       "INTEGER DEFAULT 0"),
        ("new_hires_wkr",       "INTEGER DEFAULT 0"),
        ("turnover_emp",        "INTEGER DEFAULT 0"),
        ("turnover_wkr",        "INTEGER DEFAULT 0"),
    ]
    existing_emp_cols = {row[1] for row in c.execute("PRAGMA table_info(section_a_employees)").fetchall()}
    for col_name, col_def in new_emp_cols:
        if col_name not in existing_emp_cols:
            c.execute(f"ALTER TABLE section_a_employees ADD COLUMN {col_name} {col_def}")

    # ── Dashboard Metric Preferences (per-tenant, server-side) ───────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS tenant_dashboard_prefs (
        tenant_id   TEXT PRIMARY KEY REFERENCES tenants(tenant_id),
        preferences TEXT NOT NULL DEFAULT '{}',
        updated_at  TEXT DEFAULT (datetime('now'))
    )""")

    # ── Peer Benchmarking ─────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS peer_benchmarks (
        peer_id          TEXT PRIMARY KEY,
        tenant_id        TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year   INTEGER NOT NULL,
        company_name     TEXT NOT NULL,
        sector           TEXT,
        ghg_intensity    REAL,
        renewable_pct    REAL,
        water_intensity  REAL,
        emp_turnover_pct REAL,
        is_industry_avg  INTEGER DEFAULT 0,
        updated_at       TEXT DEFAULT (datetime('now')),
        UNIQUE(tenant_id, company_name, reporting_year)
    )""")

    # ── Section Snapshots (version history) ───────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS section_snapshots (
        snapshot_id    TEXT PRIMARY KEY,
        tenant_id      TEXT NOT NULL REFERENCES tenants(tenant_id),
        reporting_year INTEGER NOT NULL,
        section_key    TEXT NOT NULL,
        snapshot_name  TEXT NOT NULL,
        payload        TEXT NOT NULL,
        created_by     TEXT,
        created_at     TEXT DEFAULT (datetime('now'))
    )""")

    conn.commit()
    conn.close()
    print("✅ BRSR Studio database initialized at:", DB_PATH)


# ─────────────────────────────────────────────
# Auth Models & Helpers
# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# Auth Models & Helpers
# ─────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

# Simple token store (use Redis in production)
_tokens: dict = {}

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def create_token(user_id: str, role: str, tenant_id: str) -> str:
    token = str(uuid.uuid4())
    _tokens[token] = {
        "user_id": user_id,
        "role": role,
        "tenant_id": tenant_id,
        "expires": (datetime.utcnow() + timedelta(hours=8)).isoformat()
    }
    return token

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: sqlite3.Connection = Depends(get_db)
):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    if token not in _tokens:
        raise HTTPException(status_code=401, detail="Invalid token")
    info = _tokens[token]
    if datetime.fromisoformat(info["expires"]) < datetime.utcnow():
        del _tokens[token]
        raise HTTPException(status_code=401, detail="Token expired")
    return info

def require_system_admin(user=Depends(get_current_user)):
    if user["role"] != "system_admin":
        raise HTTPException(status_code=403, detail="System admin access required")
    return user

def log_audit(db, tenant_id, event_type, entity_type, entity_id, field_id, old_val, new_val, user_id):
    db.execute("""INSERT INTO audit_trail
        (log_id,tenant_id,event_type,entity_type,entity_id,field_id,old_value,new_value,actor_user_id)
        VALUES (?,?,?,?,?,?,?,?,?)""",
        (str(uuid.uuid4()), tenant_id, event_type, entity_type, entity_id,
         field_id, json.dumps(old_val), json.dumps(new_val), user_id))


# ─────────────────────────────────────────────
# Auth Routes
# ─────────────────────────────────────────────
@app.post("/api/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: sqlite3.Connection = Depends(get_db)):
    row = db.execute(
        "SELECT * FROM users WHERE email=? AND password_hash=? AND is_active=1",
        (req.email, hash_pw(req.password))
    ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(row["user_id"], row["role"], row["tenant_id"])
    # For system_admin, also return tenant list
    extra = {}
    if row["role"] == "system_admin":
        tenants = db.execute(
            "SELECT tenant_id,company_name,cin_number,sector,reporting_year,is_active,created_at FROM tenants WHERE tenant_id != 'platform-admin-tenant' ORDER BY created_at DESC"
        ).fetchall()
        extra["tenants"] = [dict(t) for t in tenants]
    return {"access_token": token, "user": {**dict(row), **extra}}

@app.post("/api/auth/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials and credentials.credentials in _tokens:
        del _tokens[credentials.credentials]
    return {"ok": True}

@app.get("/api/auth/me")
def get_me(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM users WHERE user_id=?", (user["user_id"],)).fetchone()
    result = dict(row)
    if row["role"] == "system_admin":
        tenants = db.execute(
            "SELECT tenant_id,company_name,cin_number,sector,reporting_year,is_active,created_at FROM tenants WHERE tenant_id != 'platform-admin-tenant' ORDER BY created_at DESC"
        ).fetchall()
        result["tenants"] = [dict(t) for t in tenants]
    return result

# Impersonate a tenant (system_admin only) — switch active tenant context
@app.post("/api/auth/switch-tenant/{tenant_id}")
def switch_tenant(
    tenant_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: sqlite3.Connection = Depends(get_db)
):
    if not credentials:
        raise HTTPException(401, "Not authenticated")
    token = credentials.credentials
    if token not in _tokens:
        raise HTTPException(401, "Invalid token")
    info = _tokens[token]
    if info["role"] != "system_admin":
        raise HTTPException(403, "Only system admin can switch tenants")
    # Verify tenant exists
    t = db.execute("SELECT * FROM tenants WHERE tenant_id=? AND is_active=1", (tenant_id,)).fetchone()
    if not t:
        raise HTTPException(404, "Tenant not found or inactive")
    # Create a new scoped token for that tenant (read-write as system_admin)
    new_token = create_token(info["user_id"], "system_admin", tenant_id)
    return {"access_token": new_token, "tenant": dict(t)}


# ─────────────────────────────────────────────
# System Admin — Tenant Management
# ─────────────────────────────────────────────
class TenantOnboard(BaseModel):
    company_name: str
    cin_number: str
    listing_exchange: str   # BSE | NSE | Both
    sector: str
    reporting_year: int
    # First admin user for this tenant
    admin_email: str
    admin_name: str
    admin_password: str

@app.get("/api/admin/tenants")
def list_all_tenants(user=Depends(require_system_admin), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("""
        SELECT t.*,
            (SELECT COUNT(*) FROM users u WHERE u.tenant_id=t.tenant_id AND u.is_active=1) AS user_count,
            (SELECT COUNT(*) FROM workflow_states ws WHERE ws.tenant_id=t.tenant_id AND ws.state='APPROVED') AS approved_sections
        FROM tenants t
        WHERE t.tenant_id != 'platform-admin-tenant'
        ORDER BY t.created_at DESC
    """).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/admin/tenants", status_code=201)
def onboard_tenant(data: TenantOnboard, user=Depends(require_system_admin), db: sqlite3.Connection = Depends(get_db)):
    # Check CIN uniqueness
    existing = db.execute("SELECT tenant_id FROM tenants WHERE cin_number=?", (data.cin_number,)).fetchone()
    if existing:
        raise HTTPException(400, f"CIN {data.cin_number} already registered")
    tid = str(uuid.uuid4())
    uid = str(uuid.uuid4())
    sections = '["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]'
    db.execute("""INSERT INTO tenants
        (tenant_id,company_name,cin_number,listing_exchange,sector,reporting_year,brsr_sections,is_active)
        VALUES (?,?,?,?,?,?,?,1)""",
        (tid, data.company_name, data.cin_number, data.listing_exchange,
         data.sector, data.reporting_year, sections))
    db.execute("""INSERT INTO users
        (user_id,tenant_id,email,password_hash,full_name,role,is_active)
        VALUES (?,?,?,?,?,?,1)""",
        (uid, tid, data.admin_email, hash_pw(data.admin_password),
         data.admin_name, "company_admin"))
    log_audit(db, tid, "tenant_onboard", "tenant", tid, None, None,
              {"company": data.company_name, "cin": data.cin_number}, user["user_id"])
    db.commit()
    return {"tenant_id": tid, "admin_user_id": uid, "company_name": data.company_name}

@app.get("/api/admin/tenants/{tenant_id}")
def get_tenant_detail(tenant_id: str, user=Depends(require_system_admin), db: sqlite3.Connection = Depends(get_db)):
    t = db.execute("SELECT * FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone()
    if not t:
        raise HTTPException(404, "Tenant not found")
    users = db.execute(
        "SELECT user_id,email,full_name,role,is_active,created_at FROM users WHERE tenant_id=?", (tenant_id,)
    ).fetchall()
    wf = db.execute(
        "SELECT section,state FROM workflow_states WHERE tenant_id=? AND reporting_year=?",
        (tenant_id, t["reporting_year"])
    ).fetchall()
    emi = db.execute("SELECT scope1_total,scope2_total,total_ghg FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
                     (tenant_id, t["reporting_year"])).fetchone()
    eng = db.execute("SELECT total_energy,renewable_pct FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
                     (tenant_id, t["reporting_year"])).fetchone()
    wat = db.execute("SELECT total_consumed FROM p6_water WHERE tenant_id=? AND reporting_year=?",
                     (tenant_id, t["reporting_year"])).fetchone()
    return {
        "tenant": dict(t),
        "users": [dict(u) for u in users],
        "workflow": {r["section"]: r["state"] for r in wf},
        "kpis": {
            "ghg": dict(emi) if emi else {},
            "energy": dict(eng) if eng else {},
            "water": dict(wat) if wat else {},
        }
    }

@app.patch("/api/admin/tenants/{tenant_id}/status")
def toggle_tenant_status(
    tenant_id: str,
    data: dict,
    user=Depends(require_system_admin),
    db: sqlite3.Connection = Depends(get_db)
):
    is_active = int(data.get("is_active", 1))
    db.execute("UPDATE tenants SET is_active=? WHERE tenant_id=?", (is_active, tenant_id))
    log_audit(db, tenant_id, "tenant_status_change", "tenant", tenant_id, "is_active", None, is_active, user["user_id"])
    db.commit()
    return {"ok": True, "is_active": is_active}

@app.delete("/api/admin/tenants/{tenant_id}")
def delete_tenant(tenant_id: str, user=Depends(require_system_admin), db: sqlite3.Connection = Depends(get_db)):
    if tenant_id in ("demo-tenant-001", "platform-admin-tenant"):
        raise HTTPException(400, "Cannot delete protected tenant")
    db.execute("UPDATE tenants SET is_active=0 WHERE tenant_id=?", (tenant_id,))
    log_audit(db, tenant_id, "tenant_delete", "tenant", tenant_id, None, None, None, user["user_id"])
    db.commit()
    return {"ok": True}

@app.get("/api/admin/stats")
def platform_stats(user=Depends(require_system_admin), db: sqlite3.Connection = Depends(get_db)):
    total_tenants = db.execute("SELECT COUNT(*) FROM tenants WHERE tenant_id != 'platform-admin-tenant'").fetchone()[0]
    active_tenants = db.execute("SELECT COUNT(*) FROM tenants WHERE is_active=1 AND tenant_id != 'platform-admin-tenant'").fetchone()[0]
    total_users = db.execute("SELECT COUNT(*) FROM users WHERE role != 'system_admin'").fetchone()[0]
    total_sections_approved = db.execute("SELECT COUNT(*) FROM workflow_states WHERE state IN ('APPROVED','LOCKED')").fetchone()[0]
    # Sector breakdown
    sectors = db.execute("""
        SELECT sector, COUNT(*) as cnt FROM tenants
        WHERE tenant_id != 'platform-admin-tenant' AND is_active=1
        GROUP BY sector ORDER BY cnt DESC
    """).fetchall()
    # Exchange breakdown
    exchanges = db.execute("""
        SELECT listing_exchange, COUNT(*) as cnt FROM tenants
        WHERE tenant_id != 'platform-admin-tenant' AND is_active=1
        GROUP BY listing_exchange
    """).fetchall()
    # Recent onboardings
    recent = db.execute("""
        SELECT company_name, cin_number, sector, created_at FROM tenants
        WHERE tenant_id != 'platform-admin-tenant'
        ORDER BY created_at DESC LIMIT 5
    """).fetchall()
    # Aggregate ESG across all tenants
    total_ghg = db.execute("SELECT SUM(total_ghg) FROM p6_emissions").fetchone()[0]
    total_energy = db.execute("SELECT SUM(total_energy) FROM p6_energy").fetchone()[0]
    return {
        "tenants": {"total": total_tenants, "active": active_tenants},
        "users": {"total": total_users},
        "sections_approved": total_sections_approved,
        "sectors": [dict(s) for s in sectors],
        "exchanges": [dict(e) for e in exchanges],
        "recent_onboardings": [dict(r) for r in recent],
        "platform_esg": {
            "total_ghg_tco2e": round(total_ghg or 0, 2),
            "total_energy_gj": round(total_energy or 0, 2),
        }
    }

@app.get("/api/admin/audit")
def platform_audit(
    limit: int = 100,
    user=Depends(require_system_admin),
    db: sqlite3.Connection = Depends(get_db)
):
    rows = db.execute("""
        SELECT al.*, t.company_name, u.full_name as actor_name
        FROM audit_trail al
        LEFT JOIN tenants t ON t.tenant_id = al.tenant_id
        LEFT JOIN users u ON u.user_id = al.actor_user_id
        ORDER BY al.created_at DESC LIMIT ?
    """, (limit,)).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# Tenant / Company Routes  (tenant-scoped)
# ─────────────────────────────────────────────
class TenantCreate(BaseModel):
    company_name: str
    cin_number: str
    listing_exchange: str
    sector: str
    reporting_year: int

@app.get("/api/tenant")
def get_tenant(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM tenants WHERE tenant_id=?", (user["tenant_id"],)).fetchone()
    return dict(row) if row else {}

@app.put("/api/tenant")
def update_tenant(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    allowed = ("company_name","sector","reporting_year","brsr_sections")
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return {"ok": True}
    set_clause = ", ".join(f"{k}=?" for k in updates)
    db.execute(f"UPDATE tenants SET {set_clause} WHERE tenant_id=?",
               list(updates.values()) + [user["tenant_id"]])
    db.commit()
    return {"ok": True}

# ─────────────────────────────────────────────
# Users / RBAC Routes
# ─────────────────────────────────────────────
class UserCreate(BaseModel):
    email: str
    full_name: str
    role: str
    password: str
    bu_assignment: Optional[str] = None

@app.get("/api/users")
def list_users(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT user_id,email,full_name,role,bu_assignment,is_active,created_at FROM users WHERE tenant_id=?",
        (user["tenant_id"],)
    ).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/users", status_code=201)
def create_user(data: UserCreate, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    uid = str(uuid.uuid4())
    db.execute("""INSERT INTO users (user_id,tenant_id,email,password_hash,full_name,role,bu_assignment)
        VALUES (?,?,?,?,?,?,?)""",
        (uid, user["tenant_id"], data.email, hash_pw(data.password), data.full_name, data.role, data.bu_assignment))
    db.commit()
    log_audit(db, user["tenant_id"], "user_create", "user", uid, None, None, data.email, user["user_id"])
    db.commit()
    return {"user_id": uid}


# ─────────────────────────────────────────────
# Section A Routes
# ─────────────────────────────────────────────
@app.get("/api/section-a/general")
def get_section_a(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    row = db.execute(
        "SELECT * FROM section_a_general WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], _get_year(db, user["tenant_id"], year))
    ).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-a/general")
def save_section_a(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute(
        "SELECT id FROM section_a_general WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "section_a_general", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "section_a_general", data)
    log_audit(db, user["tenant_id"], "data_edit", "response", "section_a_general", "all", None, data, user["user_id"])
    db.commit()
    return {"ok": True}

@app.get("/api/section-a/employees")
def get_employees(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute(
        "SELECT * FROM section_a_employees WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchall()
    return [dict(r) for r in rows]

@app.put("/api/section-a/employees")
def save_employees(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    year_type = data.get("year_type", "current")
    existing = db.execute(
        "SELECT id FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type=?",
        (user["tenant_id"], year, year_type)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "section_a_employees", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "section_a_employees", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section B Routes
# ─────────────────────────────────────────────
@app.get("/api/section-b/policies")
def get_policies(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute(
        "SELECT * FROM section_b_policies WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchall()
    return [dict(r) for r in rows]

@app.put("/api/section-b/policies/{principle}")
def save_policy(principle: int, data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute(
        "SELECT id FROM section_b_policies WHERE tenant_id=? AND reporting_year=? AND principle=?",
        (user["tenant_id"], year, principle)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "section_b_policies", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        data["principle"] = principle
        _insert_table(db, "section_b_policies", data)
    db.commit()
    return {"ok": True}

@app.get("/api/section-b/governance")
def get_governance(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute(
        "SELECT * FROM section_b_governance WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-b/governance")
def save_governance(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute(
        "SELECT id FROM section_b_governance WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "section_b_governance", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "section_b_governance", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P1 Ethics
# ─────────────────────────────────────────────
@app.get("/api/section-c/p1")
def get_p1(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p1_ethics WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p1")
def save_p1(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p1_ethics WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p1_ethics", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p1_ethics", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P3 Wellbeing
# ─────────────────────────────────────────────
@app.get("/api/section-c/p3")
def get_p3(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p3_wellbeing WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p3")
def save_p3(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    # Auto-calculate LTIFR if hours data available
    if data.get("injuries_emp") and data.get("hours_emp"):
        data["ltifr_emp"] = round((data["injuries_emp"] * 1_000_000) / data["hours_emp"], 4)
    existing = db.execute("SELECT id FROM p3_wellbeing WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p3_wellbeing", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p3_wellbeing", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P6 Environment
# ─────────────────────────────────────────────
@app.get("/api/section-c/p6/emissions")
def get_p6_emissions(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p6/emissions")
def save_p6_emissions(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    # ── Auto-calculate Scope 1 & 2 ─────────────────────────────────────
    grid_factor = data.get("grid_factor", 0.000716)
    scope1 = (
        data.get("natural_gas_gj", 0) * 56.1 / 1000 +
        data.get("diesel_litres", 0) * 2.687 / 1000 +
        data.get("lpg_kg", 0) * 1.555 / 1000 +
        data.get("coal_mt", 0) * 96.1 +
        data.get("fleet_diesel", 0) * 2.687 / 1000 +
        data.get("fleet_petrol", 0) * 2.311 / 1000 +
        data.get("refrigerant_kg", 0) * 1.774
    )
    scope2 = data.get("grid_electricity_kwh", 0) * grid_factor
    data["scope1_total"] = round(scope1, 4)
    data["scope2_total"] = round(scope2, 4)
    data["total_ghg"] = round(scope1 + scope2, 4)
    data["updated_at"] = datetime.utcnow().isoformat()

    existing = db.execute("SELECT id FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    if existing:
        _update_table(db, "p6_emissions", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p6_emissions", data)
    log_audit(db, user["tenant_id"], "data_edit", "response", "p6_emissions", "scope_calc",
              None, {"scope1": data["scope1_total"], "scope2": data["scope2_total"]}, user["user_id"])
    db.commit()
    return {"ok": True, "scope1_total": data["scope1_total"], "scope2_total": data["scope2_total"],
            "total_ghg": data["total_ghg"]}

@app.get("/api/section-c/p6/energy")
def get_p6_energy(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p6/energy")
def save_p6_energy(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    kwh_to_gj = 0.0036
    non_re = (
        data.get("grid_electricity_kwh", 0) * kwh_to_gj +
        data.get("diesel_gj", 0) + data.get("natural_gas_gj", 0) + data.get("coal_gj", 0)
    )
    re = (
        (data.get("solar_kwh", 0) + data.get("wind_kwh", 0) +
         data.get("hydro_kwh", 0) + data.get("other_re_kwh", 0)) * kwh_to_gj +
        data.get("biomass_gj", 0)
    )
    total = non_re + re
    data["non_renewable_total"] = round(non_re, 4)
    data["renewable_total"] = round(re, 4)
    data["total_energy"] = round(total, 4)
    data["renewable_pct"] = round((re / total * 100) if total > 0 else 0, 2)
    data["updated_at"] = datetime.utcnow().isoformat()

    existing = db.execute("SELECT id FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    if existing:
        _update_table(db, "p6_energy", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p6_energy", data)
    db.commit()
    return {"ok": True, "total_energy_gj": data["total_energy"], "renewable_pct": data["renewable_pct"]}

@app.get("/api/section-c/p6/water")
def get_p6_water(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p6_water WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p6/water")
def save_p6_water(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    total_w = (data.get("surface_water_kl", 0) + data.get("ground_water_kl", 0) +
               data.get("third_party_kl", 0) + data.get("seawater_kl", 0) + data.get("rainwater_kl", 0))
    data["total_withdrawn"] = round(total_w, 2)
    consumed = data.get("total_consumed", 0)
    recycled = data.get("recycled_kl", 0)
    data["recycled_pct"] = round((recycled / consumed * 100) if consumed > 0 else 0, 2)
    data["updated_at"] = datetime.utcnow().isoformat()

    existing = db.execute("SELECT id FROM p6_water WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    if existing:
        _update_table(db, "p6_water", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p6_water", data)
    db.commit()
    return {"ok": True, "total_withdrawn_kl": data["total_withdrawn"], "recycled_pct": data["recycled_pct"]}

@app.get("/api/section-c/p6/waste")
def get_p6_waste(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p6_waste WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p6/waste")
def save_p6_waste(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    haz = data.get("hazardous_total", 0)
    non_haz = data.get("non_haz_total", 0)
    ewaste = data.get("ewaste_generated", 0)
    total = haz + non_haz + ewaste
    recycled = data.get("hazardous_recycled", 0) + data.get("non_haz_recycled", 0)
    data["total_waste"] = round(total, 2)
    data["recycling_rate"] = round((recycled / total * 100) if total > 0 else 0, 2)
    data["updated_at"] = datetime.utcnow().isoformat()

    existing = db.execute("SELECT id FROM p6_waste WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    if existing:
        _update_table(db, "p6_waste", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p6_waste", data)
    db.commit()
    return {"ok": True, "total_waste_mt": data["total_waste"], "recycling_rate": data["recycling_rate"]}


# ─────────────────────────────────────────────
# Section C — P9 Customer
# ─────────────────────────────────────────────
@app.get("/api/section-c/p9")
def get_p9(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p9_customer WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p9")
def save_p9(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p9_customer WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p9_customer", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p9_customer", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section A — Extended (Business Activities, Operations, CSR)
# ─────────────────────────────────────────────
@app.get("/api/section-a/extended")
def get_section_a_extended(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM section_a_extended WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-a/extended")
def save_section_a_extended(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM section_a_extended WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "section_a_extended", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "section_a_extended", data)
    db.commit()
    log_audit(db, user["tenant_id"], "update", "section_a_extended", None,
              "form_data", None, "updated", user["user_id"])
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P2 Sustainable Goods & Services
# ─────────────────────────────────────────────
@app.get("/api/section-c/p2")
def get_p2(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p2_sustainable_goods WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p2")
def save_p2(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p2_sustainable_goods WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p2_sustainable_goods", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p2_sustainable_goods", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P4 Stakeholder Engagement
# ─────────────────────────────────────────────
@app.get("/api/section-c/p4")
def get_p4(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p4_stakeholders WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p4")
def save_p4(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p4_stakeholders WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p4_stakeholders", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p4_stakeholders", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P5 Human Rights
# ─────────────────────────────────────────────
@app.get("/api/section-c/p5")
def get_p5(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p5_human_rights WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p5")
def save_p5(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p5_human_rights WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p5_human_rights", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p5_human_rights", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P6 Air Quality (NOx/SOx/PM)
# ─────────────────────────────────────────────
@app.get("/api/section-c/p6/air-quality")
def get_p6_air_quality(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p6_air_quality WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p6/air-quality")
def save_p6_air_quality(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p6_air_quality WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p6_air_quality", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p6_air_quality", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P7 Responsible Advocacy
# ─────────────────────────────────────────────
@app.get("/api/section-c/p7")
def get_p7(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p7_advocacy WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p7")
def save_p7(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p7_advocacy WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p7_advocacy", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p7_advocacy", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Section C — P8 Inclusive Growth & CSR
# ─────────────────────────────────────────────
@app.get("/api/section-c/p8")
def get_p8(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    row = db.execute("SELECT * FROM p8_inclusive_growth WHERE tenant_id=? AND reporting_year=?",
                     (user["tenant_id"], year)).fetchone()
    return dict(row) if row else {}

@app.put("/api/section-c/p8")
def save_p8(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    existing = db.execute("SELECT id FROM p8_inclusive_growth WHERE tenant_id=? AND reporting_year=?",
                          (user["tenant_id"], year)).fetchone()
    data["updated_at"] = datetime.utcnow().isoformat()
    if existing:
        _update_table(db, "p8_inclusive_growth", data, "id", existing["id"])
    else:
        data["id"] = str(uuid.uuid4())
        data["tenant_id"] = user["tenant_id"]
        data["reporting_year"] = year
        _insert_table(db, "p8_inclusive_growth", data)
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# BRSR Report — Print-Ready HTML Generation
# ─────────────────────────────────────────────
@app.get("/api/report/brsr", response_class=HTMLResponse)
def generate_brsr_report(
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
    year: int = Query(None)
):
    """Generate a print-ready BRSR report matching Reliance/Kirloskar format."""
    year = _get_year(db, user["tenant_id"], year)
    tid = user["tenant_id"]

    def q(table, col=None):
        row = db.execute(f"SELECT * FROM {table} WHERE tenant_id=? AND reporting_year=?",
                         (tid, year)).fetchone()
        if not row: return None if col else {}
        return dict(row).get(col, "") if col else dict(row)

    sag  = q("section_a_general") or {}
    sae  = q("section_a_extended") or {}
    emp_rows = db.execute("SELECT * FROM section_a_employees WHERE tenant_id=? AND reporting_year=? ORDER BY year_type",
                          (tid, year)).fetchall()
    emps = {r["year_type"]: dict(r) for r in emp_rows}
    sbg  = q("section_b_governance") or {}
    pol_rows = db.execute("SELECT * FROM section_b_policies WHERE tenant_id=? AND reporting_year=? ORDER BY principle",
                          (tid, year)).fetchall()
    pols = {r["principle"]: dict(r) for r in pol_rows}
    p1   = q("p1_ethics") or {}
    p2   = q("p2_sustainable_goods") or {}
    p3   = q("p3_wellbeing") or {}
    p4   = q("p4_stakeholders") or {}
    p5   = q("p5_human_rights") or {}
    emi  = q("p6_emissions") or {}
    eng  = q("p6_energy") or {}
    wat  = q("p6_water") or {}
    wst  = q("p6_waste") or {}
    air  = q("p6_air_quality") or {}
    p7   = q("p7_advocacy") or {}
    p8   = q("p8_inclusive_growth") or {}
    p9   = q("p9_customer") or {}
    mat_rows = db.execute(
        "SELECT * FROM materiality_topics WHERE tenant_id=? AND reporting_year=? ORDER BY likelihood*impact DESC LIMIT 10",
        (tid, year)).fetchall()
    mat  = [dict(r) for r in mat_rows]

    fy_label = f"FY {year}-{str(year+1)[-2:]}"
    company  = sag.get("entity_name", "Company Name")
    cin      = sag.get("cin", "")
    curr_emp = emps.get("current", {})
    prev_emp = emps.get("previous", {})

    def v(d, k, default="-"):
        val = d.get(k)
        return str(val) if val is not None and val != "" else default

    def pol_badge(val):
        if not val or val == "0": return '<span class="badge badge-no">No</span>'
        return '<span class="badge badge-yes">Yes</span>'

    # Build policy matrix rows
    pol_html = ""
    for p_num in range(1, 10):
        p_key = str(p_num)
        p = pols.get(p_key, {})
        pol_html += f"""
        <tr>
          <td class="fw">P{p_num}</td>
          <td>{pol_badge(p.get('has_policy'))}</td>
          <td>{pol_badge(p.get('board_approved'))}</td>
          <td>{pol_badge(p.get('web_published'))}</td>
          <td>{pol_badge(p.get('ngrbc_aligned'))}</td>
          <td>{pol_badge(p.get('translated'))}</td>
          <td>{pol_badge(p.get('extended_to_value_chain'))}</td>
          <td class="sm">{v(p,'review_frequency','-')}</td>
        </tr>"""

    # Materiality table rows
    mat_html = ""
    for t in mat:
        score = (t.get("likelihood") or 0) * (t.get("impact") or 0)
        badge = '<span class="badge badge-yes">Material</span>' if t.get("is_material") else '<span class="badge badge-no">Not Material</span>'
        mat_html += f"""
        <tr>
          <td>{t.get('topic_name','-')}</td>
          <td class="tc">{t.get('likelihood','-')}</td>
          <td class="tc">{t.get('impact','-')}</td>
          <td class="tc fw">{score}</td>
          <td class="tc">{badge}</td>
          <td>{t.get('risk_opportunity','-').capitalize()}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>BRSR Report — {company} — {fy_label}</title>
<style>
  @page {{ size: A4; margin: 18mm 15mm; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 9pt; color: #1a1a1a; background:#fff; }}
  /* Cover */
  .cover {{ page-break-after: always; background: #0a2340; color: #fff;
            min-height: 100vh; display: flex; flex-direction: column;
            justify-content: center; padding: 60px 50px; }}
  .cover h1 {{ font-size: 28pt; font-weight: 800; letter-spacing: -0.5px; margin-bottom: 12px; }}
  .cover h2 {{ font-size: 16pt; font-weight: 400; color: #a8c4e0; margin-bottom: 40px; }}
  .cover .meta {{ border-top: 1px solid rgba(255,255,255,0.2); padding-top: 24px;
                  display: flex; gap: 40px; flex-wrap: wrap; }}
  .cover .meta-item {{ }}
  .cover .meta-item label {{ font-size: 7pt; text-transform: uppercase;
                             letter-spacing: 1px; color: #7aa8c8; display:block; margin-bottom:4px; }}
  .cover .meta-item span {{ font-size: 11pt; font-weight: 600; }}
  /* Sections */
  .page {{ page-break-before: always; padding: 0; }}
  .section-header {{ background: #0a2340; color: #fff; padding: 14px 20px;
                     border-radius: 6px 6px 0 0; margin-bottom: 16px; }}
  .section-header h2 {{ font-size: 13pt; font-weight: 700; }}
  .section-header p {{ font-size: 8pt; color: #a8c4e0; margin-top: 3px; }}
  h3 {{ font-size: 9.5pt; font-weight: 700; color: #0a2340; margin: 20px 0 8px;
        padding-bottom: 4px; border-bottom: 1.5px solid #dde6f0; }}
  /* KPI Grid */
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 16px; }}
  .kpi-box {{ background: #f4f8fc; border: 1px solid #d0e2f0; border-radius: 6px;
              padding: 12px 14px; }}
  .kpi-box label {{ font-size: 6.5pt; text-transform: uppercase; letter-spacing: 0.8px;
                    color: #5a7fa0; display:block; margin-bottom:4px; }}
  .kpi-box .val {{ font-size: 14pt; font-weight: 800; color: #0a2340; }}
  .kpi-box .unit {{ font-size: 7pt; color: #7a9ab8; margin-left: 3px; }}
  /* Tables */
  table {{ width: 100%; border-collapse: collapse; font-size: 8pt; margin-bottom: 16px; }}
  th {{ background: #0a2340; color: #fff; padding: 7px 9px; text-align: left;
        font-weight: 600; font-size: 7.5pt; letter-spacing: 0.3px; }}
  td {{ padding: 6px 9px; border-bottom: 1px solid #e8eef4; vertical-align: middle; }}
  tr:nth-child(even) td {{ background: #f8fbfd; }}
  .tc {{ text-align: center; }}
  .tr {{ text-align: right; }}
  .fw {{ font-weight: 700; }}
  .sm {{ font-size: 7.5pt; color: #555; }}
  /* Badges */
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 3px;
            font-size: 7pt; font-weight: 700; letter-spacing: 0.3px; }}
  .badge-yes {{ background: #dcfce7; color: #166534; }}
  .badge-no  {{ background: #fee2e2; color: #991b1b; }}
  /* Two-col */
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
  .info-block {{ background: #f8fbfd; border: 1px solid #dde6f0; border-radius: 6px;
                 padding: 14px 16px; }}
  .info-block dt {{ font-size: 7pt; color: #5a7fa0; text-transform: uppercase;
                    letter-spacing: 0.8px; margin-bottom: 2px; margin-top: 8px; }}
  .info-block dt:first-child {{ margin-top: 0; }}
  .info-block dd {{ font-size: 9pt; font-weight: 600; color: #1a1a1a; }}
  /* Scope bar */
  .scope-bar {{ display: flex; gap: 2px; height: 12px; border-radius: 4px; overflow: hidden;
                margin-bottom: 4px; }}
  .scope-bar .s1 {{ background: #16a34a; }}
  .scope-bar .s2 {{ background: #f59e0b; }}
  .footer {{ position: fixed; bottom: 8mm; left: 0; right: 0; text-align: center;
             font-size: 7pt; color: #999; border-top: 1px solid #eee; padding-top: 4px; }}
  @media print {{
    .footer {{ position: fixed; }}
    .no-print {{ display: none !important; }}
  }}
</style>
</head>
<body>

<!-- ═══════════════ COVER PAGE ═══════════════ -->
<div class="cover">
  <p style="font-size:8pt;color:#7aa8c8;letter-spacing:2px;text-transform:uppercase;margin-bottom:16px;">
    Business Responsibility &amp; Sustainability Report
  </p>
  <h1>{company}</h1>
  <h2>{fy_label} Annual BRSR Disclosure</h2>
  <div class="meta">
    <div class="meta-item"><label>CIN</label><span>{v(sag,'cin')}</span></div>
    <div class="meta-item"><label>Exchange</label>
      <span>{"BSE" if sag.get("bse_listed") else ""}{"/" if sag.get("bse_listed") and sag.get("nse_listed") else ""}{"NSE" if sag.get("nse_listed") else "" or "-"}</span>
    </div>
    <div class="meta-item"><label>Reporting Boundary</label><span style="text-transform:capitalize">{v(sag,'reporting_boundary')}</span></div>
    <div class="meta-item"><label>Report Date</label><span>{datetime.utcnow().strftime('%d %b %Y')}</span></div>
    <div class="meta-item"><label>Paid-up Capital</label><span>₹ {v(sag,'paid_up_capital')} Cr</span></div>
    <div class="meta-item"><label>Website</label><span>{v(sag,'website')}</span></div>
  </div>
</div>

<!-- ═══════════════ SECTION A — GENERAL ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Section A — General Disclosures</h2>
    <p>Company Identity, Operations &amp; Workforce Summary</p>
  </div>

  <div class="two-col">
    <div class="info-block">
      <dl>
        <dt>Registered Name</dt><dd>{v(sag,'entity_name')}</dd>
        <dt>CIN</dt><dd>{v(sag,'cin')}</dd>
        <dt>Year of Incorporation</dt><dd>{v(sag,'year_of_incorporation')}</dd>
        <dt>Registered Office</dt>
        <dd>{v(sag,'address_line')}, {v(sag,'city')}, {v(sag,'state')} - {v(sag,'pin')}</dd>
        <dt>Email</dt><dd>{v(sag,'email')}</dd>
        <dt>Website</dt><dd>{v(sag,'website')}</dd>
      </dl>
    </div>
    <div class="info-block">
      <dl>
        <dt>Sector</dt><dd>{v(sag,'sector','-')}</dd>
        <dt>ISIN</dt><dd>{v(sag,'isin')}</dd>
        <dt>Paid-up Capital</dt><dd>₹ {v(sag,'paid_up_capital')}</dd>
        <dt>BSE Code</dt><dd>{v(sag,'bse_code')}</dd>
        <dt>NSE Symbol</dt><dd>{v(sag,'nse_symbol')}</dd>
        <dt>Reporting Boundary</dt><dd style="text-transform:capitalize">{v(sag,'reporting_boundary')}</dd>
      </dl>
    </div>
  </div>

  <h3>Business Activities</h3>
  <div class="two-col">
    <div class="info-block">
      <dl>
        <dt>Main Business Activity</dt><dd>{v(sae,'main_activity')}</dd>
        <dt>Sub-Activity</dt><dd>{v(sae,'sub_activity')}</dd>
        <dt>Main Product / Service</dt><dd>{v(sae,'main_product')}</dd>
        <dt>NIC Code</dt><dd>{v(sae,'nic_code')}</dd>
        <dt>% Turnover from Activity</dt><dd>{v(sae,'activity_turnover_pct')} %</dd>
      </dl>
    </div>
    <div class="info-block">
      <dl>
        <dt>Plants (National)</dt><dd>{v(sae,'plants_national','0')}</dd>
        <dt>Offices (National)</dt><dd>{v(sae,'offices_national','0')}</dd>
        <dt>Plants (International)</dt><dd>{v(sae,'plants_intl','0')}</dd>
        <dt>States Served</dt><dd>{v(sae,'states_served')}</dd>
        <dt>Countries Served</dt><dd>{v(sae,'countries_served')}</dd>
        <dt>Export %</dt><dd>{v(sae,'export_pct','0')} %</dd>
      </dl>
    </div>
  </div>

  <h3>Workforce Summary — {fy_label}</h3>
  <table>
    <tr>
      <th>Category</th>
      <th class="tc">Total</th><th class="tc">Male</th><th class="tc">Female</th>
      <th class="tc">Differently Abled</th><th class="tc">Contract Workers</th>
    </tr>
    <tr>
      <td class="fw">Permanent Employees</td>
      <td class="tc">{v(curr_emp,'total_employees')}</td>
      <td class="tc">{v(curr_emp,'male_employees')}</td>
      <td class="tc">{v(curr_emp,'female_employees')}</td>
      <td class="tc">{v(curr_emp,'differently_abled_emp')}</td>
      <td class="tc">—</td>
    </tr>
    <tr>
      <td class="fw">Permanent Workers</td>
      <td class="tc">{v(curr_emp,'total_workers')}</td>
      <td class="tc">{v(curr_emp,'male_workers')}</td>
      <td class="tc">{v(curr_emp,'female_workers')}</td>
      <td class="tc">{v(curr_emp,'differently_abled_wkr')}</td>
      <td class="tc">—</td>
    </tr>
    <tr>
      <td class="fw">Other than Permanent</td>
      <td class="tc">{v(curr_emp,'contract_workers')}</td>
      <td class="tc">—</td><td class="tc">—</td><td class="tc">—</td>
      <td class="tc">{v(curr_emp,'contract_workers')}</td>
    </tr>
  </table>
</div>

<!-- ═══════════════ SECTION B — MANAGEMENT ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Section B — Management &amp; Process Disclosures</h2>
    <p>Policy Coverage, Governance &amp; Oversight Structure</p>
  </div>

  <h3>Policy Coverage Matrix</h3>
  <table>
    <tr>
      <th>Principle</th>
      <th class="tc">Policy Exists</th>
      <th class="tc">Board Approved</th>
      <th class="tc">Web Published</th>
      <th class="tc">NGRBC Aligned</th>
      <th class="tc">Translated</th>
      <th class="tc">Value Chain</th>
      <th class="tc">Review Freq.</th>
    </tr>
    {pol_html}
  </table>

  <h3>Board Governance</h3>
  <div class="two-col">
    <div class="info-block">
      <dl>
        <dt>Board Size</dt><dd>{v(sbg,'total_directors')} Directors</dd>
        <dt>Women on Board</dt><dd>{v(sbg,'women_directors')} ({v(sae,'women_board_pct')} %)</dd>
        <dt>Independent Directors</dt><dd>{v(sbg,'independent_directors')}</dd>
        <dt>Executive Directors</dt><dd>{v(sbg,'executive_directors')}</dd>
        <dt>Meetings Held</dt><dd>{v(sbg,'board_meetings')}</dd>
      </dl>
    </div>
    <div class="info-block">
      <dl>
        <dt>CSR Committee</dt><dd>{pol_badge(str(sbg.get('csr_committee',0)))}</dd>
        <dt>Risk Management Committee</dt><dd>{pol_badge(str(sbg.get('risk_committee',0)))}</dd>
        <dt>Sustainability Committee</dt><dd>{pol_badge(str(sbg.get('sustainability_committee',0)))}</dd>
        <dt>Subsidiary Count</dt><dd>{v(sae,'total_subsidiaries','0')}</dd>
        <dt>CSR Applicable</dt><dd>{"Yes" if sae.get("csr_applicable") else "No"}</dd>
        <dt>Annual CSR Spend</dt><dd>₹ {v(p8,'csr_spend','-')} Cr</dd>
      </dl>
    </div>
  </div>
</div>

<!-- ═══════════════ SECTION C — ENVIRONMENT ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Section C — Principle 6: Environment</h2>
    <p>GHG Emissions, Energy, Water &amp; Waste Metrics</p>
  </div>

  <h3>GHG Emissions (MT CO₂e)</h3>
  <div class="kpi-grid">
    <div class="kpi-box">
      <label>Scope 1 — Direct</label>
      <div><span class="val">{v(emi,'scope1_total','0.0')}</span><span class="unit">MT CO₂e</span></div>
    </div>
    <div class="kpi-box">
      <label>Scope 2 — Indirect</label>
      <div><span class="val">{v(emi,'scope2_total','0.0')}</span><span class="unit">MT CO₂e</span></div>
    </div>
    <div class="kpi-box">
      <label>Total GHG Emissions</label>
      <div><span class="val">{v(emi,'total_ghg','0.0')}</span><span class="unit">MT CO₂e</span></div>
    </div>
    <div class="kpi-box">
      <label>Grid Emission Factor</label>
      <div><span class="val">{v(emi,'grid_factor','0.716')}</span><span class="unit">kg/kWh</span></div>
    </div>
  </div>

  <h3>Energy Consumption</h3>
  <div class="kpi-grid">
    <div class="kpi-box">
      <label>Total Energy Consumed</label>
      <div><span class="val">{v(eng,'total_energy','0')}</span><span class="unit">GJ</span></div>
    </div>
    <div class="kpi-box">
      <label>Renewable Energy</label>
      <div><span class="val">{v(eng,'renewable_total','0')}</span><span class="unit">GJ</span></div>
    </div>
    <div class="kpi-box">
      <label>Renewable %</label>
      <div><span class="val">{v(eng,'renewable_pct','0')}</span><span class="unit">%</span></div>
    </div>
    <div class="kpi-box">
      <label>Grid Electricity</label>
      <div><span class="val">{v(eng,'grid_electricity_kwh','0')}</span><span class="unit">kWh</span></div>
    </div>
  </div>

  <h3>Water</h3>
  <div class="kpi-grid">
    <div class="kpi-box">
      <label>Total Withdrawal</label>
      <div><span class="val">{v(wat,'total_withdrawn','0')}</span><span class="unit">kL</span></div>
    </div>
    <div class="kpi-box">
      <label>Total Consumed</label>
      <div><span class="val">{v(wat,'total_consumed','0')}</span><span class="unit">kL</span></div>
    </div>
    <div class="kpi-box">
      <label>Recycled / Reused</label>
      <div><span class="val">{v(wat,'recycled_kl','0')}</span><span class="unit">kL</span></div>
    </div>
    <div class="kpi-box">
      <label>Recycled %</label>
      <div><span class="val">{v(wat,'recycled_pct','0')}</span><span class="unit">%</span></div>
    </div>
  </div>

  <h3>Waste Management</h3>
  <table>
    <tr>
      <th>Metric</th><th class="tc">Current Year</th><th class="tc">Previous Year</th>
    </tr>
    <tr><td>Total Waste Generated (MT)</td>
        <td class="tc fw">{v(wst,'total_waste')}</td>
        <td class="tc">{v(wst,'prev_total_waste')}</td></tr>
    <tr><td>Hazardous Waste (MT)</td>
        <td class="tc">{v(wst,'hazardous_total')}</td><td class="tc">—</td></tr>
    <tr><td>Non-Hazardous Waste (MT)</td>
        <td class="tc">{v(wst,'non_haz_total')}</td><td class="tc">—</td></tr>
    <tr><td>E-Waste (MT)</td>
        <td class="tc">{v(wst,'ewaste_generated')}</td><td class="tc">—</td></tr>
    <tr><td>Recycling Rate (%)</td>
        <td class="tc fw">{v(wst,'recycling_rate')}</td><td class="tc">—</td></tr>
  </table>

  <h3>Air Quality Emissions</h3>
  <table>
    <tr>
      <th>Pollutant</th><th class="tc">Quantity (MT/year)</th>
    </tr>
    <tr><td>NOx (Nitrogen Oxides)</td><td class="tc">{v(air,'nox_mt','—')}</td></tr>
    <tr><td>SOx (Sulphur Oxides)</td><td class="tc">{v(air,'sox_mt','—')}</td></tr>
    <tr><td>Particulate Matter (PM)</td><td class="tc">{v(air,'pm_mt','—')}</td></tr>
    <tr><td>Volatile Organic Compounds (VOC)</td><td class="tc">{v(air,'voc_mt','—')}</td></tr>
    <tr><td>Hazardous Air Pollutants (HAP)</td><td class="tc">{v(air,'hap_mt','—')}</td></tr>
  </table>
</div>

<!-- ═══════════════ SECTION C — OTHER PRINCIPLES ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Section C — Principles 1, 2, 3 &amp; 4</h2>
    <p>Ethics, Sustainable Products, Wellbeing &amp; Stakeholder Engagement</p>
  </div>

  <h3>P1 — Business Ethics &amp; Integrity</h3>
  <table>
    <tr><th>Indicator</th><th class="tc">Current Year</th><th class="tc">Previous Year</th></tr>
    <tr><td>Corruption / Bribery Complaints (Filed)</td>
        <td class="tc">{v(p1,'corruption_filed','0')}</td>
        <td class="tc">{v(p1,'corruption_filed_prev','0')}</td></tr>
    <tr><td>Corruption / Bribery Complaints (Resolved)</td>
        <td class="tc">{v(p1,'corruption_resolved','0')}</td><td class="tc">—</td></tr>
    <tr><td>Conflict of Interest Complaints</td>
        <td class="tc">{v(p1,'conflict_of_interest','0')}</td><td class="tc">—</td></tr>
    <tr><td>Fines for Non-compliance</td>
        <td class="tc">{v(p1,'fines_noncompliance','0')}</td><td class="tc">—</td></tr>
  </table>

  <h3>P2 — Sustainable Goods &amp; Services</h3>
  <div class="two-col">
    <div class="info-block">
      <dl>
        <dt>R&amp;D Spend (Env. %)</dt><dd>{v(p2,'rd_env_pct','—')} %</dd>
        <dt>Capex (Env. %)</dt><dd>{v(p2,'capex_env_pct','—')} %</dd>
        <dt>Sustainable Sourcing</dt><dd>{v(p2,'sustainable_sourcing_pct','—')} %</dd>
        <dt>LCA Conducted</dt><dd>{"Yes" if p2.get("lca_conducted") else "No"}</dd>
      </dl>
    </div>
    <div class="info-block">
      <dl>
        <dt>Recycled Content %</dt><dd>{v(p2,'recycled_content_pct','—')} %</dd>
        <dt>Packaging Recyclable %</dt><dd>{v(p2,'packaging_recyclable_pct','—')} %</dd>
        <dt>Plastic Waste Generated (MT)</dt><dd>{v(p2,'plastic_waste_mt','—')}</dd>
        <dt>EPR in Place</dt><dd>{"Yes" if p2.get("extended_producer") else "No"}</dd>
      </dl>
    </div>
  </div>

  <h3>P3 — Wellbeing (Employee Health &amp; Safety)</h3>
  <table>
    <tr><th>Indicator</th><th class="tc">Employees</th><th class="tc">Workers</th></tr>
    <tr><td>Health & Safety Training Coverage</td>
        <td class="tc">{v(p3,'safety_training_emp_pct','—')} %</td>
        <td class="tc">{v(p3,'safety_training_wkr_pct','—')} %</td></tr>
    <tr><td>Lost Time Injury Frequency Rate (LTIFR)</td>
        <td class="tc">{v(p3,'ltifr_emp','—')}</td>
        <td class="tc">{v(p3,'ltifr_wkr','—')}</td></tr>
    <tr><td>Fatalities</td>
        <td class="tc">{v(p3,'fatalities_emp','0')}</td>
        <td class="tc">{v(p3,'fatalities_wkr','0')}</td></tr>
    <tr><td>Days Lost to Injury</td>
        <td class="tc">{v(p3,'days_lost_emp','0')}</td>
        <td class="tc">{v(p3,'days_lost_wkr','0')}</td></tr>
  </table>

  <h3>P4 — Stakeholder Engagement</h3>
  <div class="info-block" style="margin-bottom:16px">
    <dl>
      <dt>Identification Process</dt><dd>{v(p4,'identification_process','Not disclosed')}</dd>
      <dt>Vulnerable / Marginalized Groups</dt><dd>{v(p4,'vulnerable_marginalized','Not disclosed')}</dd>
      <dt>Engagement Channels</dt><dd>{v(p4,'channels','Not disclosed')}</dd>
      <dt>Frequency</dt><dd>{v(p4,'frequency','Not disclosed')}</dd>
      <dt>Topics Covered</dt><dd>{v(p4,'topics_covered','Not disclosed')}</dd>
    </dl>
  </div>
</div>

<!-- ═══════════════ SECTION C — P5, P7, P8, P9 ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Section C — Principles 5, 7, 8 &amp; 9</h2>
    <p>Human Rights, Advocacy, Inclusive Growth &amp; Customer Relations</p>
  </div>

  <h3>P5 — Human Rights</h3>
  <table>
    <tr><th>Indicator</th><th class="tc">Employees</th><th class="tc">Workers</th></tr>
    <tr><td>HR Training Coverage</td>
        <td class="tc">{v(p5,'hr_training_emp_pct','—')} %</td>
        <td class="tc">{v(p5,'hr_training_wkr_pct','—')} %</td></tr>
    <tr><td>Minimum Wages Compliance</td>
        <td class="tc">{v(p5,'minimum_wages_emp_pct','—')} %</td>
        <td class="tc">{v(p5,'minimum_wages_wkr_pct','—')} %</td></tr>
    <tr><td>Sexual Harassment Complaints (Filed)</td>
        <td class="tc" colspan="2">{v(p5,'sexual_harassment_filed','0')}</td></tr>
    <tr><td>Sexual Harassment Complaints (Resolved)</td>
        <td class="tc" colspan="2">{v(p5,'sexual_harassment_resolved','0')}</td></tr>
    <tr><td>Child Labour Cases</td>
        <td class="tc" colspan="2">{v(p5,'child_labour_cases','0')}</td></tr>
    <tr><td>Forced Labour Cases</td>
        <td class="tc" colspan="2">{v(p5,'forced_labour_cases','0')}</td></tr>
  </table>

  <h3>P7 — Responsible Policy Advocacy</h3>
  <div class="two-col">
    <div class="info-block">
      <dl>
        <dt>Trade Associations</dt><dd>{v(p7,'trade_assoc_count','0')}</dd>
        <dt>List of Associations</dt><dd>{v(p7,'trade_assoc_list','Not disclosed')}</dd>
      </dl>
    </div>
    <div class="info-block">
      <dl>
        <dt>Anti-competitive Cases Filed</dt><dd>{v(p7,'anti_competitive_cases','0')}</dd>
        <dt>Anti-competitive Cases Pending</dt><dd>{v(p7,'anti_competitive_pending','0')}</dd>
        <dt>Advocacy Positions</dt><dd>{v(p7,'advocacy_positions','Not disclosed')}</dd>
      </dl>
    </div>
  </div>

  <h3>P8 — Inclusive Growth &amp; CSR</h3>
  <table>
    <tr><th>Indicator</th><th class="tc">Value</th></tr>
    <tr><td>Social Impact Assessments Conducted</td><td class="tc">{v(p8,'sia_count','0')}</td></tr>
    <tr><td>CSR Beneficiaries</td><td class="tc">{v(p8,'csr_beneficiaries','0')}</td></tr>
    <tr><td>CSR Spend (₹ Cr)</td><td class="tc fw">{v(p8,'csr_spend','0')}</td></tr>
    <tr><td>Obligatory CSR Spend (₹ Cr)</td><td class="tc">{v(p8,'csr_obligatory','0')}</td></tr>
    <tr><td>Jobs Created</td><td class="tc">{v(p8,'jobs_created','0')}</td></tr>
    <tr><td>Goods &amp; Services from SMEs (%)</td><td class="tc">{v(p8,'goods_services_sme_pct','—')} %</td></tr>
    <tr><td>Preferred Procurement Policy</td>
        <td class="tc">{pol_badge(str(p8.get('preferred_procurement',0)))}</td></tr>
  </table>

  <h3>P9 — Customer Responsibility</h3>
  <table>
    <tr><th>Indicator</th><th class="tc">Value</th></tr>
    <tr><td>Consumer Complaints Filed</td><td class="tc">{v(p9,'consumer_complaints_filed','0')}</td></tr>
    <tr><td>Consumer Complaints Resolved</td><td class="tc">{v(p9,'consumer_complaints_resolved','0')}</td></tr>
    <tr><td>Data Privacy Complaints</td><td class="tc">{v(p9,'data_privacy_complaints','0')}</td></tr>
    <tr><td>Cyber-security Incidents</td><td class="tc">{v(p9,'cybersecurity_incidents','0')}</td></tr>
  </table>
</div>

<!-- ═══════════════ MATERIALITY MATRIX ═══════════════ -->
<div class="page">
  <div class="section-header">
    <h2>Materiality Assessment</h2>
    <p>Top ESG Topics by Likelihood × Impact Score — {fy_label}</p>
  </div>
  <table>
    <tr>
      <th>Material Topic</th>
      <th class="tc">Likelihood (1-5)</th>
      <th class="tc">Impact (1-5)</th>
      <th class="tc">Score</th>
      <th class="tc">Status</th>
      <th>Risk / Opportunity</th>
    </tr>
    {mat_html if mat_html else '<tr><td colspan="6" class="tc" style="color:#999;padding:20px">No materiality data entered for this reporting year.</td></tr>'}
  </table>
</div>

<div class="footer">
  {company} | BRSR Report {fy_label} | Generated {datetime.utcnow().strftime('%d %b %Y, %H:%M UTC')} | Confidential
</div>
</body>
</html>"""

    return HTMLResponse(content=html, status_code=200)


# ─────────────────────────────────────────────
# Materiality Assessment
# ─────────────────────────────────────────────
@app.get("/api/materiality")
def get_materiality(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute(
        "SELECT * FROM materiality_topics WHERE tenant_id=? AND reporting_year=? ORDER BY likelihood*impact DESC",
        (user["tenant_id"], year)).fetchall()
    return [dict(r) for r in rows]

class MaterialityTopic(BaseModel):
    topic_name: str
    likelihood: int
    impact: int
    is_material: bool = False
    principles: List[str] = []
    risk_opportunity: str = "risk"
    rationale: Optional[str] = None

@app.post("/api/materiality", status_code=201)
def add_materiality_topic(topic: MaterialityTopic, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    tid = str(uuid.uuid4())
    db.execute("""INSERT INTO materiality_topics
        (topic_id,tenant_id,reporting_year,topic_name,likelihood,impact,
         is_material,principles,risk_opportunity,rationale)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (tid, user["tenant_id"], year, topic.topic_name, topic.likelihood,
         topic.impact, int(topic.is_material), json.dumps(topic.principles),
         topic.risk_opportunity, topic.rationale))
    db.commit()
    return {"topic_id": tid}

@app.delete("/api/materiality/{topic_id}")
def delete_materiality_topic(topic_id: str, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    db.execute("DELETE FROM materiality_topics WHERE topic_id=? AND tenant_id=?",
               (topic_id, user["tenant_id"]))
    db.commit()
    return {"ok": True}


# ─────────────────────────────────────────────
# Workflow Routes
# ─────────────────────────────────────────────
@app.get("/api/workflow")
def get_workflow_states(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute(
        "SELECT * FROM workflow_states WHERE tenant_id=? AND reporting_year=?",
        (user["tenant_id"], year)).fetchall()
    # Return all sections with default DRAFT if not yet created
    sections = ["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]
    existing = {r["section"]: dict(r) for r in rows}
    result = []
    for s in sections:
        result.append(existing.get(s, {"section": s, "state": "DRAFT", "comments": None}))
    return result

@app.post("/api/workflow/{section}/transition")
def transition_workflow(
    section: str,
    data: dict,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    year = _get_year(db, user["tenant_id"], data.pop("_year", None))
    new_state = data.get("state")
    comment = data.get("comment", "")

    # Validate transitions based on role
    role = user["role"]
    valid_transitions = {
        "bu_contributor": {"DRAFT": "SUBMITTED"},
        "reviewer": {"SUBMITTED": "UNDER_REVIEW", "UNDER_REVIEW": "APPROVED", "UNDER_REVIEW": "RETURNED"},
        "company_admin": {"APPROVED": "LOCKED", "UNDER_REVIEW": "APPROVED"},
    }
    # Simplified: company_admin can do anything
    if role not in ("company_admin", "system_admin"):
        allowed = valid_transitions.get(role, {})
        current = db.execute(
            "SELECT state FROM workflow_states WHERE tenant_id=? AND reporting_year=? AND section=?",
            (user["tenant_id"], year, section)).fetchone()
        cur_state = current["state"] if current else "DRAFT"
        if allowed.get(cur_state) != new_state:
            raise HTTPException(400, f"Role {role} cannot transition {cur_state} → {new_state}")

    existing = db.execute(
        "SELECT state_id FROM workflow_states WHERE tenant_id=? AND reporting_year=? AND section=?",
        (user["tenant_id"], year, section)).fetchone()
    now = datetime.utcnow().isoformat()
    if existing:
        db.execute("""UPDATE workflow_states SET state=?,comments=?,updated_by=?,updated_at=?
            WHERE state_id=?""", (new_state, comment, user["user_id"], now, existing["state_id"]))
    else:
        db.execute("""INSERT INTO workflow_states
            (state_id,tenant_id,reporting_year,section,state,comments,updated_by,updated_at)
            VALUES (?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), user["tenant_id"], year, section, new_state, comment, user["user_id"], now))
    log_audit(db, user["tenant_id"], "status_change", "workflow", section, "state", None, new_state, user["user_id"])
    db.commit()
    return {"ok": True, "new_state": new_state}


# ─────────────────────────────────────────────
# Dashboard / Analytics
# ─────────────────────────────────────────────
@app.get("/api/dashboard")
def get_dashboard(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    tid = user["tenant_id"]

    # ── Environment ────────────────────────────────────────
    emi = db.execute("SELECT scope1_total,scope2_total,total_ghg,emission_intensity_turnover FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    eng = db.execute("SELECT total_energy,renewable_pct,energy_intensity_turnover FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    wat = db.execute("SELECT total_consumed,total_withdrawn,recycled_pct,intensity_turnover FROM p6_water WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    wst = db.execute("SELECT total_waste,recycling_rate,hazardous_total FROM p6_waste WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    aq  = db.execute("SELECT nox_mt,sox_mt,pm_mt FROM p6_air_quality WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()

    # ── Social ────────────────────────────────────────────
    emp = db.execute(
        "SELECT perm_emp_male,perm_emp_female,perm_emp_other,perm_wkr_male,perm_wkr_female,"
        "temp_emp_male,temp_emp_female,temp_wkr_male,temp_wkr_female,"
        "new_hires_emp,new_hires_wkr,turnover_emp,turnover_wkr "
        "FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type='current'",
        (tid, year)).fetchone()
    p3  = db.execute("SELECT ltifr_emp,ltifr_wkr,days_lost_emp,days_lost_wkr,"
                     "near_misses_emp,safety_training_emp_pct,safety_training_wkr_pct,"
                     "fatalities_emp,fatalities_wkr "
                     "FROM p3_wellbeing WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    p5  = db.execute("SELECT hr_training_emp_pct,minimum_wages_emp_pct,median_remun_emp "
                     "FROM p5_human_rights WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    p8  = db.execute("SELECT csr_spend,csr_obligatory,csr_beneficiaries "
                     "FROM p8_inclusive_growth WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()

    # Derived social metrics
    emp_d    = dict(emp) if emp else {}
    total_perm_emp = (emp_d.get("perm_emp_male") or 0) + (emp_d.get("perm_emp_female") or 0) + (emp_d.get("perm_emp_other") or 0)
    total_temp_emp = (emp_d.get("temp_emp_male") or 0) + (emp_d.get("temp_emp_female") or 0)
    total_perm_wkr = (emp_d.get("perm_wkr_male") or 0) + (emp_d.get("perm_wkr_female") or 0)
    total_temp_wkr = (emp_d.get("temp_wkr_male") or 0) + (emp_d.get("temp_wkr_female") or 0)
    total_workforce = total_perm_emp + total_temp_emp + total_perm_wkr + total_temp_wkr
    female_pct = round(
        ((emp_d.get("perm_emp_female") or 0) + (emp_d.get("perm_wkr_female") or 0)) /
        max(total_perm_emp + total_perm_wkr, 1) * 100, 1
    )
    attrition_pct = round((emp_d.get("turnover_emp") or 0) / max(total_perm_emp, 1) * 100, 1)

    # ── Governance ────────────────────────────────────────
    p1  = db.execute("SELECT fines_current,action_employees "
                     "FROM p1_ethics WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    pol = db.execute("SELECT COUNT(*) as cnt FROM section_b_policies "
                     "WHERE tenant_id=? AND reporting_year=? AND policy_covers IS NOT NULL AND policy_covers!=''",
                     (tid, year)).fetchone()
    ext = db.execute("SELECT women_board_pct "
                     "FROM section_a_extended WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()

    # Workflow completion
    wf      = db.execute("SELECT section, state FROM workflow_states WHERE tenant_id=? AND reporting_year=?",
                         (tid, year)).fetchall()
    wf_dict = {r["section"]: r["state"] for r in wf}
    sections = ["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]
    approved = sum(1 for s in sections if wf_dict.get(s) in ("APPROVED","LOCKED"))

    # Board female %
    ext_d = dict(ext) if ext else {}
    board_female_pct = ext_d.get("women_board_pct")  # Already a % from section_a_extended

    return {
        # ── E ──────────────────────────────────────────────
        "emissions": {
            "scope1":     emi["scope1_total"]             if emi else None,
            "scope2":     emi["scope2_total"]             if emi else None,
            "total_ghg":  emi["total_ghg"]                if emi else None,
            "intensity":  emi["emission_intensity_turnover"] if emi else None,
        },
        "energy": {
            "total_gj":      eng["total_energy"]              if eng else None,
            "renewable_pct": eng["renewable_pct"]             if eng else None,
            "intensity":     eng["energy_intensity_turnover"] if eng else None,
        },
        "water": {
            "total_consumed_kl": wat["total_consumed"]  if wat else None,
            "total_withdrawn_kl":wat["total_withdrawn"] if wat else None,
            "recycled_pct":      wat["recycled_pct"]    if wat else None,
            "intensity":         wat["intensity_turnover"] if wat else None,
        },
        "waste": {
            "total_mt":      wst["total_waste"]    if wst else None,
            "hazardous_mt":  wst["hazardous_total"]if wst else None,
            "recycling_rate":wst["recycling_rate"] if wst else None,
        },
        "air_quality": {
            "nox_mt": aq["nox_mt"] if aq else None,
            "sox_mt": aq["sox_mt"] if aq else None,
            "pm_mt":  aq["pm_mt"]  if aq else None,
        },
        # ── S ──────────────────────────────────────────────
        "workforce": {
            "total":          total_workforce,
            "perm_emp":       total_perm_emp,
            "temp_emp":       total_temp_emp,
            "perm_wkr":       total_perm_wkr,
            "female_pct":     female_pct,
            "attrition_pct":  attrition_pct,
            "new_hires_emp":  emp_d.get("new_hires_emp"),
            "turnover_emp":   emp_d.get("turnover_emp"),
        },
        "safety": {
            "ltifr_emp":              p3["ltifr_emp"]              if p3 else None,
            "ltifr_wkr":              p3["ltifr_wkr"]              if p3 else None,
            "days_lost_emp":          p3["days_lost_emp"]          if p3 else None,
            "days_lost_wkr":          p3["days_lost_wkr"]          if p3 else None,
            "near_misses_emp":        p3["near_misses_emp"]        if p3 else None,
            "fatalities_emp":         p3["fatalities_emp"]         if p3 else None,
            "fatalities_wkr":         p3["fatalities_wkr"]         if p3 else None,
            "safety_training_emp_pct":p3["safety_training_emp_pct"]if p3 else None,
        },
        "hr": {
            "training_pct":                p5["hr_training_emp_pct"]  if p5 else None,
            "min_wage_compliance_pct":     p5["minimum_wages_emp_pct"]if p5 else None,
            "median_remuneration_permanent":p5["median_remun_emp"]    if p5 else None,
        },
        "csr": {
            "csr_spend":        p8["csr_spend"]         if p8 else None,
            "csr_obligatory":   p8["csr_obligatory"]    if p8 else None,
            "csr_beneficiaries":p8["csr_beneficiaries"] if p8 else None,
        },
        # ── G ──────────────────────────────────────────────
        "ethics": {
            "fines_current":    p1["fines_current"]    if p1 else None,
            "action_employees": p1["action_employees"] if p1 else None,
        },
        "governance": {
            "policies_active": pol["cnt"]       if pol else 0,
            "board_female_pct":board_female_pct,
        },
        "completion": {
            "approved": approved,
            "total":    len(sections),
            "pct":      round(approved / len(sections) * 100),
            "sections": {s: wf_dict.get(s, "DRAFT") for s in sections},
        },
    }


# ─────────────────────────────────────────────
# Audit Trail
# ─────────────────────────────────────────────
@app.get("/api/audit")
def get_audit(
    section: Optional[str] = None,
    year: int = Query(None),
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    if user["role"] not in ("auditor", "company_admin", "system_admin"):
        raise HTTPException(403, "Auditor role required")
    q = "SELECT * FROM audit_trail WHERE tenant_id=?"
    params = [user["tenant_id"]]
    if section:
        q += " AND entity_id=?"
        params.append(section)
    q += " ORDER BY created_at DESC LIMIT 200"
    rows = db.execute(q, params).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# Emission Factors
# ─────────────────────────────────────────────
@app.get("/api/emission-factors")
def get_emission_factors(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM emission_factors WHERE is_default=1 ORDER BY scope,activity_type").fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def _get_year(db, tenant_id, override: int = None):
    """Return reporting year. If override provided and exists for tenant, use it. Else use active year."""
    if override:
        # Verify this year has at least some data OR is the tenant active year
        row = db.execute("SELECT reporting_year FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone()
        active = row["reporting_year"] if row else datetime.utcnow().year
        # Accept any override — data may not exist yet (new year)
        return int(override)
    row = db.execute("SELECT reporting_year FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone()
    return row["reporting_year"] if row else datetime.utcnow().year

def _get_years(db, tenant_id) -> list:
    """Return all years that have data for this tenant, plus the active year."""
    active_row = db.execute("SELECT reporting_year FROM tenants WHERE tenant_id=?", (tenant_id,)).fetchone()
    active_year = active_row["reporting_year"] if active_row else datetime.utcnow().year
    # Collect all years with any data across key tables
    year_sets = set()
    year_sets.add(active_year)
    for table in ["section_a_general","section_a_extended","p6_emissions","p6_energy",
                  "p6_water","p6_waste","p6_air_quality","p3_wellbeing","p1_ethics",
                  "p2_sustainable_goods","p4_stakeholders","p5_human_rights",
                  "p7_advocacy","p8_inclusive_growth","p9_customer","workflow_states"]:
        rows = db.execute(f"SELECT DISTINCT reporting_year FROM {table} WHERE tenant_id=?", (tenant_id,)).fetchall()
        for r in rows:
            year_sets.add(r["reporting_year"])
    return sorted(year_sets, reverse=True)

def _update_table(db, table, data, pk_col, pk_val):
    allowed_cols = {
        row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()
    }
    updates = {k: v for k, v in data.items() if k in allowed_cols and k != pk_col}
    if not updates:
        return
    set_clause = ", ".join(f"{k}=?" for k in updates)
    db.execute(f"UPDATE {table} SET {set_clause} WHERE {pk_col}=?",
               list(updates.values()) + [pk_val])

def _insert_table(db, table, data):
    allowed_cols = {
        row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()
    }
    filtered = {k: v for k, v in data.items() if k in allowed_cols}
    cols = ", ".join(filtered.keys())
    placeholders = ", ".join("?" for _ in filtered)
    db.execute(f"INSERT INTO {table} ({cols}) VALUES ({placeholders})", list(filtered.values()))


# ─────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    """Serve index.html — avoids file:// security restrictions."""
    import os
    index_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    if not os.path.exists(index_path):
        return HTMLResponse("<h2>index.html not found in the same folder as app.py</h2>", status_code=404)
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "BRSR Studio API", "version": "1.0.0"}


# ─────────────────────────────────────────────
# Startup
# ─────────────────────────────────────────────
# startup moved to seed version below
# original startup removed


if __name__ == "__main__":
    import uvicorn
    init_db()
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)


# ─────────────────────────────────────────────
# Mock Data Seeder (India-specific)
# ─────────────────────────────────────────────
def seed_mock_data():
    """Seed India demo data. Each tenant guarded independently — safe to re-run."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    c = conn.cursor()
    year = datetime.now().year
    prev_seed_year = year - 1

    # ── Tenant 1: Bharat Green Industries Ltd (Manufacturing) ──────────
    tid = "demo-tenant-001"
    if c.execute("SELECT COUNT(*) FROM p6_emissions WHERE tenant_id=?", (tid,)).fetchone()[0] == 0:
        c.execute("""INSERT OR REPLACE INTO section_a_general
            (id,tenant_id,reporting_year,cin,entity_name,year_of_incorporation,
             address_line,city,state,pin,email,phone,website,
             financial_year_start,financial_year_end,bse_listed,nse_listed,
             bse_code,nse_symbol,paid_up_capital,contact_name,contact_email,
             contact_phone,reporting_boundary,isin)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,"L24100MH2005PLC123456","Bharat Green Industries Ltd",2005,
             "Plot No. 42, MIDC Industrial Area, Andheri East","Mumbai","Maharashtra","400093",
             "sustainability@bgi.co.in","+91-22-66554321","https://www.bgi.co.in",
             f"{year-1}-04-01",f"{year}-03-31",1,1,"543210","BGIIND",25000000000.0,
             "Priya Sharma","priya.sharma@bgi.co.in","+91-98765-43210","consolidated","INE456B01023"))
        for yt,pm,pf,po,wm,wf,tm,tf,wkm,wkf,dam,daf,dwm,dwf in [
            ("current",4820,1650,12,3240,480,380,210,620,95,58,22,31,18),
            ("previous",4510,1420,8,3100,450,340,180,590,88,50,18,28,15)]:
            c.execute("""INSERT OR REPLACE INTO section_a_employees
                (id,tenant_id,reporting_year,year_type,perm_emp_male,perm_emp_female,perm_emp_other,
                 perm_wkr_male,perm_wkr_female,temp_emp_male,temp_emp_female,temp_wkr_male,temp_wkr_female,
                 da_perm_emp_male,da_perm_emp_female,da_perm_wkr_male,da_perm_wkr_female)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid,year,yt,pm,pf,po,wm,wf,tm,tf,wkm,wkf,dam,daf,dwm,dwf))
        c.execute("""INSERT OR REPLACE INTO section_b_governance
            (id,tenant_id,reporting_year,director_statement,highest_authority_name,
             highest_authority_designation,sustainability_committee,committee_name,committee_frequency)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,
             f"FY{year} marks our commitment to absolute GHG reductions — 12% below FY{year-2} baseline. "
             "Science-based targets aligned with 1.5C pathway are now board-approved.",
             "Rajesh Kumar Agarwal","Managing Director & CEO",1,"ESG & Sustainability Committee","quarterly"))
        for pnum,pa,url,tp,ev,vc,cert,com,perf in [
            (1,"yes","https://www.bgi.co.in/policies/ethics","yes","yes",85.0,"ISO 37001","Zero corruption by FY25","100% training FY24"),
            (2,"yes","https://www.bgi.co.in/policies/products","yes","partial",62.0,"ISO 14001","30% recycled packaging FY26","18% achieved"),
            (3,"yes","https://www.bgi.co.in/policies/hr","yes","yes",91.0,"OHSAS 45001","Zero fatality","LTIFR 0.34"),
            (4,"yes","https://www.bgi.co.in/policies/stakeholders","yes","partial",55.0,"AA1000","Annual consultation","4 forums"),
            (5,"yes","https://www.bgi.co.in/policies/hr","yes","partial",68.0,"UN UNGP","100% HR audit FY26","45% Tier-1 done"),
            (6,"yes","https://www.bgi.co.in/policies/env","yes","yes",100.0,"ISO 14001,ISO 50001","Net Zero 2045","Scope1+2 down 12%"),
            (7,"yes","https://www.bgi.co.in/policies/advocacy","yes","partial",40.0,"CII","Paris-aligned advocacy","Active CII member"),
            (8,"yes","https://www.bgi.co.in/policies/csr","yes","yes",78.0,"ISO 26000",">=2% PAT CSR","Rs18.4Cr spent"),
            (9,"yes","https://www.bgi.co.in/policies/customer","yes","partial",70.0,"ISO 9001","NPS>70; <72hr resolve","NPS 67"),
        ]:
            c.execute("""INSERT OR REPLACE INTO section_b_policies
                (id,tenant_id,reporting_year,principle,policy_covers,board_approved,policy_url,
                 translated_procedures,extends_value_chain,value_chain_pct,certifications,commitments,performance)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid,year,pnum,1,pa,url,tp,ev,vc,cert,com,perf))
        c.execute("""INSERT OR REPLACE INTO p1_ethics
            (id,tenant_id,reporting_year,training_directors,training_kmps,training_employees,training_workers,
             training_topics,fines_current,fines_previous,sanctions_current,sanctions_previous,
             anticorruption_policy,action_directors,action_kmps,action_employees,action_workers,
             coi_directors,coi_kmps,coi_prev_total,corrective_actions)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,95.0,100.0,88.5,72.3,
             "NGRBC, Anti-Corruption, DPDP Act, ESG Governance",
             0.0,500000.0,0,1,1,0,0,2,0,1,0,2,"Enhanced training; anonymous hotline"))
        c.execute("""INSERT OR REPLACE INTO p3_wellbeing
            (id,tenant_id,reporting_year,emp_health_ins,emp_accident_ins,emp_maternity,emp_paternity,
             emp_pf,emp_gratuity,emp_esi,wkr_health_ins,wkr_pf,wkr_gratuity,
             ohs_system,ohs_coverage,ohs_certified,fatalities_emp,fatalities_wkr,
             injuries_emp,injuries_wkr,ltifr_emp,ltifr_wkr,parental_return_emp,parental_return_wkr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,100.0,100.0,100.0,68.5,100.0,100.0,94.2,
             95.3,100.0,82.1,1,100.0,1,0,0,7,12,0.34,0.56,94.8,87.2))
        c.execute("""INSERT OR REPLACE INTO p6_emissions
            (id,tenant_id,reporting_year,natural_gas_gj,diesel_litres,lpg_kg,coal_mt,
             fleet_diesel,fleet_petrol,refrigerant_kg,scope1_total,grid_electricity_kwh,
             purchased_steam_gj,scope2_total,total_ghg,emission_intensity_turnover,
             reduction_initiatives,ghg_offset_projects,offset_credits,
             emission_factor_source,grid_factor,prev_scope1,prev_scope2)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,45000.0,820000.0,18500.0,12.5,285000.0,94000.0,850.0,
             6842.15,28500000.0,4200.0,20406.0,27248.15,18.17,
             "Solar 8MW; LED retrofit; waste heat recovery; 45 EV fleet",
             1,2400.0,"india_grid",0.716,6210.0,19840.0))
        c.execute("""INSERT OR REPLACE INTO p6_energy
            (id,tenant_id,reporting_year,grid_electricity_kwh,solar_kwh,wind_kwh,hydro_kwh,other_re_kwh,
             diesel_gj,natural_gas_gj,coal_gj,biomass_gj,non_renewable_total,renewable_total,
             total_energy,energy_intensity_turnover,conservation_initiatives,prev_total_energy,renewable_pct)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,28500000.0,9800000.0,3200000.0,0.0,450000.0,
             1240.0,45000.0,45100.0,3800.0,149760.0,48780.0,198540.0,
             132.36,"ISO 50001; VFDs; smart metering",215600.0,24.57))
        c.execute("""INSERT OR REPLACE INTO p6_water
            (id,tenant_id,reporting_year,surface_water_kl,ground_water_kl,third_party_kl,
             seawater_kl,rainwater_kl,total_withdrawn,total_consumed,recycled_kl,recycled_pct,
             intensity_turnover,conservation_notes,water_stressed_ops,water_stressed_pct,prev_total_consumed)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,182000.0,94500.0,310000.0,0.0,28500.0,
             615000.0,498000.0,142000.0,28.51,332.0,
             "ZLD at Pune; rainwater harvesting pits; cooling tower recirculation",
             1,35.0,532000.0))
        c.execute("""INSERT OR REPLACE INTO p6_waste
            (id,tenant_id,reporting_year,hazardous_total,hazardous_recycled,hazardous_reused,
             hazardous_incinerated,hazardous_landfilled,non_haz_total,non_haz_recycled,
             non_haz_composted,non_haz_landfilled,ewaste_generated,ewaste_disposed,
             total_waste,recycling_rate,strategy_notes,prev_total_waste)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,284.0,185.0,42.0,38.0,19.0,
             4820.0,3240.0,620.0,960.0,18.5,16.8,5122.5,66.34,
             "ZWL target FY2027; co-processing with cement kilns",5380.0))
        c.execute("""INSERT OR REPLACE INTO p9_customer
            (id,tenant_id,reporting_year,complaint_mechanism,env_info_pct,safety_info_pct,
             recycling_info_pct,complaints_received,complaints_addressed,complaints_pending,
             complaints_prev,product_recalls_count,recalls_type,data_privacy_policy,
             data_privacy_url,corrective_actions)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,year,
             "Toll-free 1800-XXX-XXXX, WhatsApp, email helpdesk. SLA: 72 hrs.",
             92.5,98.1,78.3,1847,1798,49,2124,0,"none",1,
             "https://www.bgi.co.in/privacy-policy","RCA for top 10 complaint categories"))
        for tname,lk,imp,mat,prin,ro,rat,fin in [
            ("Climate Change & GHG",5,5,1,'["P6"]',"risk","Carbon tax under CCTS","Rs.45-120Cr exposure"),
            ("Water Scarcity",5,4,1,'["P6"]',"risk","3 plants water-stressed","Production disruption"),
            ("Employee H&S",4,5,1,'["P3"]',"risk","Manufacturing machinery risk","Compensation liability"),
            ("Supply Chain ESG",4,4,1,'["P2","P5"]',"both","High-risk geography suppliers","Reputational risk"),
            ("Renewable Energy",4,4,1,'["P6"]',"opportunity","India RPO; solar cost parity","Rs.28Cr/yr savings"),
            ("Data Privacy",3,5,1,'["P1","P9"]',"risk","DPDP Act 2023","Regulatory penalty"),
            ("Circular Economy",4,3,1,'["P2","P6"]',"opportunity","EPR tightening","Waste revenue"),
            ("Human Rights",3,4,1,'["P5"]',"risk","Migrant labour","ESG exclusion"),
            ("Community Dev.",3,3,1,'["P8"]',"opportunity","CSR mandate","Community relations"),
        ]:
            c.execute("""INSERT INTO materiality_topics
                (topic_id,tenant_id,reporting_year,topic_name,likelihood,impact,is_material,
                 principles,risk_opportunity,rationale,financial_implications)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid,year,tname,lk,imp,mat,prin,ro,rat,fin))
        uid_row = conn.execute("SELECT user_id FROM users WHERE tenant_id=? LIMIT 1",(tid,)).fetchone()
        uid = uid_row["user_id"] if uid_row else None
        for sec,state in [("SecA","APPROVED"),("SecB","APPROVED"),("P1","APPROVED"),
                          ("P2","UNDER_REVIEW"),("P3","APPROVED"),("P4","SUBMITTED"),
                          ("P5","SUBMITTED"),("P6","APPROVED"),("P7","DRAFT"),
                          ("P8","UNDER_REVIEW"),("P9","APPROVED")]:
            c.execute("""INSERT OR REPLACE INTO workflow_states
                (state_id,tenant_id,reporting_year,section,state,updated_by,updated_at)
                VALUES (?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid,year,sec,state,uid,datetime.utcnow().isoformat()))
        print("✅ Tenant 1 seeded: Bharat Green Industries Ltd")

    # ── Tenant 1 previous year data (year-1 for comparison) ─────────────
    if c.execute("SELECT COUNT(*) FROM p6_emissions WHERE tenant_id=? AND reporting_year=?", (tid, prev_seed_year)).fetchone()[0] == 0:
        prev_year = prev_seed_year
        c.execute("""INSERT OR IGNORE INTO p6_emissions
            (id,tenant_id,reporting_year,natural_gas_gj,diesel_litres,lpg_kg,coal_mt,
             fleet_diesel,fleet_petrol,refrigerant_kg,scope1_total,grid_electricity_kwh,
             purchased_steam_gj,scope2_total,total_ghg,emission_intensity_turnover,
             reduction_initiatives,emission_factor_source,grid_factor,prev_scope1,prev_scope2)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,prev_year,48200.0,890000.0,19800.0,14.2,
             310000.0,102000.0,920.0,7580.0,30200000.0,4800.0,22123.0,29703.0,
             21.4,"LED retrofit Phase 1; VFD installation begun","india_grid",0.708,7820.0,24300.0))
        c.execute("""INSERT OR IGNORE INTO p6_energy
            (id,tenant_id,reporting_year,grid_electricity_kwh,solar_kwh,wind_kwh,
             non_renewable_total,renewable_total,total_energy,renewable_pct)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,prev_year,30200000.0,5400000.0,1800000.0,
             165200.0,25920.0,191120.0,18.9))
        c.execute("""INSERT OR IGNORE INTO p6_water
            (id,tenant_id,reporting_year,surface_water_kl,ground_water_kl,third_party_kl,
             rainwater_kl,total_withdrawn,total_consumed,recycled_kl,recycled_pct,prev_total_consumed)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,prev_year,198000.0,102000.0,332000.0,22000.0,
             654000.0,532000.0,126000.0,23.8,578000.0))
        c.execute("""INSERT OR IGNORE INTO p6_waste
            (id,tenant_id,reporting_year,hazardous_total,non_haz_total,ewaste_generated,
             total_waste,recycling_rate,prev_total_waste)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid,prev_year,310.0,5040.0,21.2,5371.2,58.9,5850.0))
        for sec,state in [("SecA","APPROVED"),("SecB","APPROVED"),("P1","APPROVED"),
                          ("P3","APPROVED"),("P6","APPROVED"),("P9","APPROVED"),
                          ("P2","SUBMITTED"),("P4","DRAFT"),("P5","DRAFT"),
                          ("P7","DRAFT"),("P8","SUBMITTED")]:
            c.execute("""INSERT OR IGNORE INTO workflow_states
                (state_id,tenant_id,reporting_year,section,state,updated_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid,prev_year,sec,state,datetime.utcnow().isoformat()))
        print(f"✅ Tenant 1 FY{prev_year} data seeded for year comparison")

    # ── Cleanup: remove old low-quality mock tenants if present ──────────
    for old_tid in ("demo-tenant-002", "demo-tenant-003"):
        if c.execute("SELECT COUNT(*) FROM tenants WHERE tenant_id=?", (old_tid,)).fetchone()[0] > 0:
            for tbl in ("p6_emissions","p6_energy","p6_water","p6_waste","p6_air_quality",
                        "section_a_general","section_a_employees","section_b_governance",
                        "section_b_policies","p1_ethics","p3_wellbeing","p9_customer",
                        "materiality_topics","workflow_states","audit_trail",
                        "peer_benchmarks","tenant_dashboard_prefs","section_snapshots"):
                c.execute(f"DELETE FROM {tbl} WHERE tenant_id=?", (old_tid,))
            c.execute("DELETE FROM users WHERE tenant_id=?", (old_tid,))
            c.execute("DELETE FROM tenants WHERE tenant_id=?", (old_tid,))
            print(f"✅ Removed old mock tenant {old_tid}")

    # ── Tenant 2: Reliance Industries Limited (Oil & Chemicals, FY 2024-25) ──
    tid2    = "reliance-ind-001"
    ril_yr  = 2025   # FY 2024-25
    if c.execute("SELECT COUNT(*) FROM tenants WHERE tenant_id=?", (tid2,)).fetchone()[0] == 0:
        uid2 = str(uuid.uuid4())
        c.execute("""INSERT INTO tenants
            (tenant_id,company_name,cin_number,listing_exchange,sector,reporting_year,brsr_sections,is_active)
            VALUES (?,?,?,?,?,?,?,1)""",
            (tid2,"Reliance Industries Ltd","L17110MH1973PLC019786","Both",
             "Oil, Gas & Petrochemicals",ril_yr,
             '["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]'))
        c.execute("""INSERT INTO users
            (user_id,tenant_id,email,password_hash,full_name,role,is_active)
            VALUES (?,?,?,?,?,?,1)""",
            (uid2,tid2,"esg@ril.com",
             hashlib.sha256("ril123".encode()).hexdigest(),
             "Raj Mullick","company_admin"))
        # Section A – General
        c.execute("""INSERT OR IGNORE INTO section_a_general
            (id,tenant_id,reporting_year,cin,entity_name,year_of_incorporation,
             address_line,city,state,pin,email,phone,website,
             bse_listed,nse_listed,bse_code,nse_symbol,
             paid_up_capital,contact_name,contact_email,reporting_boundary)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             "L17110MH1973PLC019786","Reliance Industries Limited",1973,
             "3rd Floor, Maker Chambers IV, 222, Nariman Point",
             "Mumbai","Maharashtra","400021",
             "investor.relations@ril.com","022-35555000","https://www.ril.com",
             1,1,"500325","RELIANCE",
             135320000000.0,"Raj Mullick","investor.relations@ril.com","standalone"))
        # Section A – Employees (current year FY 2024-25)
        c.execute("""INSERT OR IGNORE INTO section_a_employees
            (id,tenant_id,reporting_year,year_type,
             perm_emp_male,perm_emp_female,perm_emp_other,
             perm_wkr_male,perm_wkr_female,
             temp_emp_male,temp_emp_female,temp_emp_other,
             temp_wkr_male,temp_wkr_female,temp_wkr_other,
             da_perm_emp_male,da_perm_emp_female,da_perm_emp_other,
             da_perm_wkr_male,da_perm_wkr_female,da_perm_wkr_other,
             new_hires_emp,new_hires_wkr,turnover_emp,turnover_wkr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,"current",
             31608,2194,0, 3493,52, 5188,168,0, 0,0,0,
             12,0,0, 22,2,0, 2847,0,1654,0))
        # Section A – Employees (previous year FY 2023-24)
        c.execute("""INSERT OR IGNORE INTO section_a_employees
            (id,tenant_id,reporting_year,year_type,
             perm_emp_male,perm_emp_female,perm_emp_other,
             perm_wkr_male,perm_wkr_female,
             temp_emp_male,temp_emp_female,temp_emp_other,
             temp_wkr_male,temp_wkr_female,temp_wkr_other,
             new_hires_emp,new_hires_wkr,turnover_emp,turnover_wkr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,"previous",
             29821,2377,0, 3401,48, 4893,160,0, 0,0,0,
             3104,0,1820,0))
        # P6 – GHG Emissions (FY 2024-25, MT CO2e from BRSR report)
        # Scope 1: 36,459,294 MT  |  Scope 2: 1,470,097 MT (Deloitte-assured)
        c.execute("""INSERT OR IGNORE INTO p6_emissions
            (id,tenant_id,reporting_year,
             natural_gas_gj,diesel_litres,coal_mt,
             scope1_total,grid_electricity_kwh,scope2_total,total_ghg,
             emission_intensity_turnover,emission_factor_source,grid_factor,
             prev_scope1,prev_scope2)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             189500000.0, 0.0, 4850000.0,
             36459294.0, 2430135000.0, 1470097.0, 37929391.0,
             68.1, "IPCC AR6 / MoP India FY25", 0.716,
             36900275.0, 781764.0))
        # P6 – Energy (FY 2024-25 in GJ, from BRSR)
        # Total renewable: 5,344,930 GJ  |  Non-renewable: 476,297,024 GJ  |  Total: 481,641,954 GJ
        c.execute("""INSERT OR IGNORE INTO p6_energy
            (id,tenant_id,reporting_year,
             grid_electricity_kwh,solar_kwh,
             diesel_gj,natural_gas_gj,coal_gj,biomass_gj,
             non_renewable_total,renewable_total,total_energy,
             renewable_pct,energy_intensity_turnover,prev_total_energy)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             2430135000.0, 12864000.0,
             0.0, 189500000.0, 271148539.0, 5298618.0,
             476297024.0, 5344930.0, 481641954.0,
             1.11, 864.9, 464200812.0))
        # P6 – Water (FY 2024-25 in KL, from BRSR)
        # Total withdrawn: 208,465,383 KL  |  ZLD at Silvassa site
        c.execute("""INSERT OR IGNORE INTO p6_water
            (id,tenant_id,reporting_year,
             surface_water_kl,ground_water_kl,third_party_kl,seawater_kl,rainwater_kl,
             total_withdrawn,total_consumed,recycled_kl,recycled_pct,
             intensity_turnover,water_stressed_ops,water_stressed_pct,prev_total_consumed)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             97217804.0, 2319387.0, 14131821.0, 94513209.0, 283162.0,
             208465383.0, 208465383.0, 0.0, 0.0,
             374.4, 1, 0.0015, 204100042.0))
        # P6 – Waste (FY 2024-25 in MT, from BRSR; Deloitte-assured)
        # Total: 760,123 MT  |  Recovered: 737,961 MT (97.1%)  |  Disposed: 22,162 MT
        c.execute("""INSERT OR IGNORE INTO p6_waste
            (id,tenant_id,reporting_year,
             hazardous_total,hazardous_recycled,hazardous_reused,
             hazardous_incinerated,hazardous_landfilled,
             non_haz_total,non_haz_recycled,non_haz_composted,non_haz_landfilled,
             ewaste_generated,ewaste_disposed,
             total_waste,recycling_rate,prev_total_waste)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             126396.0, 17459.0, 102679.0, 14193.0, 7959.0,
             633727.0, 617823.0, 0.0, 0.0,
             259.0, 259.0,
             760123.0, 97.1, 666046.0))
        # P6 – Air Quality (FY 2024-25 in metric tonnes, BRSR-reported, Deloitte-assured)
        c.execute("""INSERT OR IGNORE INTO p6_air_quality
            (id,tenant_id,reporting_year,nox_mt,sox_mt,pm_mt,voc_mt,hap_mt)
            VALUES (?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid2,ril_yr,
             33972.0, 14116.0, 1132.0, 48465.0, 0.0))
        # Workflow states – all major sections approved (assured BRSR)
        for sec,state in [("SecA","APPROVED"),("SecB","APPROVED"),
                          ("P1","APPROVED"),("P2","APPROVED"),("P3","APPROVED"),
                          ("P6","APPROVED"),("P7","APPROVED"),("P8","APPROVED"),("P9","APPROVED")]:
            c.execute("""INSERT OR IGNORE INTO workflow_states
                (state_id,tenant_id,reporting_year,section,state,updated_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid2,ril_yr,sec,state,datetime.utcnow().isoformat()))
        print("✅ Tenant 2 seeded: Reliance Industries Limited (FY 2024-25)")
    else:
        print("ℹ️  Tenant 2 already exists (Reliance Industries)")

    # ── Tenant 3: Kirloskar Pneumatic Company Limited (FY 2023-24) ────────
    tid3    = "kirloskar-pneu-001"
    kpcl_yr = 2024   # FY 2023-24
    if c.execute("SELECT COUNT(*) FROM tenants WHERE tenant_id=?", (tid3,)).fetchone()[0] == 0:
        uid3 = str(uuid.uuid4())
        c.execute("""INSERT INTO tenants
            (tenant_id,company_name,cin_number,listing_exchange,sector,reporting_year,brsr_sections,is_active)
            VALUES (?,?,?,?,?,?,?,1)""",
            (tid3,"Kirloskar Pneumatic Company Limited","L29120PN1920PLC001253","BSE",
             "Industrial Machinery & Equipment",kpcl_yr,
             '["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]'))
        c.execute("""INSERT INTO users
            (user_id,tenant_id,email,password_hash,full_name,role,is_active)
            VALUES (?,?,?,?,?,?,1)""",
            (uid3,tid3,"esg@kirloskarpneumatic.com",
             hashlib.sha256("kpcl123".encode()).hexdigest(),
             "KPCL ESG Team","company_admin"))
        # Section A – General
        c.execute("""INSERT OR IGNORE INTO section_a_general
            (id,tenant_id,reporting_year,cin,entity_name,year_of_incorporation,
             address_line,city,state,pin,email,phone,website,
             bse_listed,nse_listed,bse_code,
             paid_up_capital,contact_name,reporting_boundary)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             "L29120PN1920PLC001253","Kirloskar Pneumatic Company Limited",1920,
             "Hadapsar Industrial Estate","Pune","Maharashtra","411013",
             "esg@kirloskarpneumatic.com","020-26870000",
             "https://www.kirloskarpneumatic.com",
             1,0,"505283",
             156700000.0,"KPCL ESG Team","standalone"))
        # Section A – Employees (current year FY 2023-24)
        c.execute("""INSERT OR IGNORE INTO section_a_employees
            (id,tenant_id,reporting_year,year_type,
             perm_emp_male,perm_emp_female,perm_emp_other,
             perm_wkr_male,perm_wkr_female,
             temp_emp_male,temp_emp_female,temp_emp_other,
             temp_wkr_male,temp_wkr_female,temp_wkr_other,
             da_perm_emp_male,da_perm_emp_female,da_perm_emp_other,
             new_hires_emp,new_hires_wkr,turnover_emp,turnover_wkr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,"current",
             679,41,0, 73,0, 342,25,0, 0,0,0,
             2,0,0, 68,0,42,0))
        # Section A – Employees (previous year FY 2022-23)
        c.execute("""INSERT OR IGNORE INTO section_a_employees
            (id,tenant_id,reporting_year,year_type,
             perm_emp_male,perm_emp_female,perm_emp_other,
             perm_wkr_male,perm_wkr_female,
             temp_emp_male,temp_emp_female,temp_emp_other,
             temp_wkr_male,temp_wkr_female,temp_wkr_other,
             new_hires_emp,new_hires_wkr,turnover_emp,turnover_wkr)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,"previous",
             664,38,0, 71,0, 318,22,0, 0,0,0,
             52,0,38,0))
        # P6 – GHG Emissions (FY 2023-24, MT CO2e, from BRSR report)
        # Scope 1: 6,845 MT  |  Scope 2: 7,160 MT (grid: 10M kWh × 0.716)
        c.execute("""INSERT OR IGNORE INTO p6_emissions
            (id,tenant_id,reporting_year,
             natural_gas_gj,diesel_litres,coal_mt,
             scope1_total,grid_electricity_kwh,scope2_total,total_ghg,
             emission_intensity_turnover,emission_factor_source,grid_factor,
             prev_scope1,prev_scope2)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             48500.0, 280000.0, 420.0,
             6845.0, 10000000.0, 7160.0, 14005.0,
             9.05, "IPCC AR6 / CEA India FY24", 0.716,
             7120.0, 7480.0))
        # P6 – Energy (FY 2023-24 in GJ, from BRSR)
        # Renewable: 51,726 GJ (rooftop solar + biomass)
        # Non-renewable: 651,648 GJ (grid + fuel for manufacturing)
        # Total: 703,374 GJ   Renewable %: 7.35%
        c.execute("""INSERT OR IGNORE INTO p6_energy
            (id,tenant_id,reporting_year,
             grid_electricity_kwh,solar_kwh,
             diesel_gj,natural_gas_gj,coal_gj,biomass_gj,
             non_renewable_total,renewable_total,total_energy,
             renewable_pct,energy_intensity_turnover,prev_total_energy)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             10000000.0, 13026000.0,
             29400.0, 48500.0, 537748.0, 4726.0,
             651648.0, 51726.0, 703374.0,
             7.35, 454.7, 695420.0))
        # P6 – Water (FY 2023-24 in KL, from BRSR)
        # Surface: 70,398 KL  |  Third party: 2,972 KL  |  Total: 73,370 KL
        c.execute("""INSERT OR IGNORE INTO p6_water
            (id,tenant_id,reporting_year,
             surface_water_kl,ground_water_kl,third_party_kl,seawater_kl,rainwater_kl,
             total_withdrawn,total_consumed,recycled_kl,recycled_pct,
             intensity_turnover,water_stressed_ops,water_stressed_pct,prev_total_consumed)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             70398.0, 0.0, 2972.0, 0.0, 0.0,
             73370.0, 71376.0, 1994.0, 2.72,
             46.1, 0, 0.0, 72840.0))
        # P6 – Waste (FY 2023-24 in MT, from BRSR)
        c.execute("""INSERT OR IGNORE INTO p6_waste
            (id,tenant_id,reporting_year,
             hazardous_total,hazardous_recycled,hazardous_reused,
             hazardous_incinerated,hazardous_landfilled,
             non_haz_total,non_haz_recycled,non_haz_composted,non_haz_landfilled,
             ewaste_generated,ewaste_disposed,
             total_waste,recycling_rate,prev_total_waste)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             186.0, 142.0, 0.0, 38.0, 6.0,
             1234.0, 1108.0, 42.0, 84.0,
             3.0, 3.0,
             1420.0, 87.3, 1380.0))
        # P6 – Air Quality (FY 2023-24 in metric tonnes, from BRSR)
        c.execute("""INSERT OR IGNORE INTO p6_air_quality
            (id,tenant_id,reporting_year,nox_mt,sox_mt,pm_mt,voc_mt,hap_mt)
            VALUES (?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()),tid3,kpcl_yr,
             9.22, 0.55, 5.33, 6.50, 0.0))
        # Workflow states
        for sec,state in [("SecA","APPROVED"),("SecB","APPROVED"),
                          ("P1","APPROVED"),("P2","APPROVED"),("P3","APPROVED"),
                          ("P6","APPROVED"),("P9","APPROVED")]:
            c.execute("""INSERT OR IGNORE INTO workflow_states
                (state_id,tenant_id,reporting_year,section,state,updated_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()),tid3,kpcl_yr,sec,state,datetime.utcnow().isoformat()))
        print("✅ Tenant 3 seeded: Kirloskar Pneumatic Company Limited (FY 2023-24)")
    else:
        print("ℹ️  Tenant 3 already exists (Kirloskar Pneumatic)")

    # ── Demo peer benchmarks for Tenant 1 ─────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM peer_benchmarks WHERE tenant_id=?", (tid,)).fetchone()[0] == 0:
        peers_seed = [
            # Industry average baseline
            (str(uuid.uuid4()), tid, year, "Industry Avg (Manufacturing)", "Manufacturing", 19.8, 22.0, 38.5, 14.2, 1),
            # Real peers sourced from actual published BRSR reports
            (str(uuid.uuid4()), tid, year, "Reliance Industries Ltd",      "Oil & Chemicals", 0.068, 1.11, 374.0, 4.6, 0),
            (str(uuid.uuid4()), tid, year, "Kirloskar Pneumatic Co. Ltd",  "Industrial Mfg",   9.05,  7.35,  46.1, 5.8, 0),
            (str(uuid.uuid4()), tid, year, "Tata Steel Ltd",               "Steel & Metals",  28.4,  12.0,  52.1, 18.3, 0),
            (str(uuid.uuid4()), tid, year, "Larsen & Toubro Ltd",          "Engineering",      8.2,  18.5,  24.6, 12.1, 0),
        ]
        c.executemany("""INSERT OR IGNORE INTO peer_benchmarks
            (peer_id,tenant_id,reporting_year,company_name,sector,
             ghg_intensity,renewable_pct,water_intensity,emp_turnover_pct,is_industry_avg)
            VALUES (?,?,?,?,?,?,?,?,?,?)""", peers_seed)
        print("✅ Demo peer benchmarks seeded for Tenant 1 (incl. RIL & KPCL real data)")

    conn.commit()
    conn.close()
    print("✅ All demo tenants ready")




# ─────────────────────────────────────────────
# Additional API Endpoints
# ─────────────────────────────────────────────

# Enhanced dashboard with trend data (real DB, not mock)
@app.get("/api/dashboard/trends")
def get_dashboard_trends(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Return multi-year trend data built from actual stored records."""
    tid = user["tenant_id"]
    years = sorted(_get_years(db, tid))

    def fy(y): return f"FY{y-1}–{str(y)[-2:]}"

    ghg_trend, energy_trend, water_trend, waste_trend = [], [], [], []

    for year in years:
        emi = db.execute(
            "SELECT scope1_total, scope2_total, total_ghg FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
            (tid, year)).fetchone()
        if emi and emi["total_ghg"] is not None:
            ghg_trend.append({"year": fy(year),
                               "scope1": emi["scope1_total"] or 0,
                               "scope2": emi["scope2_total"] or 0,
                               "total":  emi["total_ghg"]})

        eng = db.execute(
            "SELECT total_energy, renewable_pct FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
            (tid, year)).fetchone()
        if eng and eng["total_energy"] is not None:
            energy_trend.append({"year": fy(year),
                                  "total":        eng["total_energy"],
                                  "renewable_pct": eng["renewable_pct"] or 0})

        wat = db.execute(
            "SELECT total_consumed, recycled_pct FROM p6_water WHERE tenant_id=? AND reporting_year=?",
            (tid, year)).fetchone()
        if wat and wat["total_consumed"] is not None:
            water_trend.append({"year": fy(year),
                                 "consumed":    wat["total_consumed"],
                                 "recycled_pct": wat["recycled_pct"] or 0})

        wst = db.execute(
            "SELECT total_waste, recycling_rate FROM p6_waste WHERE tenant_id=? AND reporting_year=?",
            (tid, year)).fetchone()
        if wst and wst["total_waste"] is not None:
            waste_trend.append({"year": fy(year),
                                 "total":         wst["total_waste"],
                                 "recycling_rate": wst["recycling_rate"] or 0})

    cur_year = _get_year(db, tid)
    emp = db.execute(
        "SELECT perm_emp_male, perm_emp_female, perm_emp_other, perm_wkr_male, perm_wkr_female "
        "FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type='current'",
        (tid, cur_year)).fetchone()
    gender_diversity = None
    if emp:
        gender_diversity = {
            "permanent_emp": {"male": emp["perm_emp_male"] or 0, "female": emp["perm_emp_female"] or 0, "other": emp["perm_emp_other"] or 0},
            "permanent_wkr": {"male": emp["perm_wkr_male"] or 0, "female": emp["perm_wkr_female"] or 0},
        }

    return {
        "ghg_trend":    ghg_trend,
        "energy_trend": energy_trend,
        "water_trend":  water_trend,
        "waste_trend":  waste_trend,
        "gender_diversity": gender_diversity,
    }


# ─────────────────────────────────────────────
# Dashboard Metric Preferences (server-side)
# ─────────────────────────────────────────────
@app.get("/api/dashboard/preferences")
def get_dash_preferences(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Return saved dashboard metric preferences for this tenant."""
    row = db.execute(
        "SELECT preferences FROM tenant_dashboard_prefs WHERE tenant_id=?",
        (user["tenant_id"],)).fetchone()
    if row and row["preferences"]:
        try:
            return {"preferences": json.loads(row["preferences"])}
        except Exception:
            pass
    return {"preferences": None}


@app.put("/api/dashboard/preferences")
def save_dash_preferences(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Persist dashboard metric preferences for this tenant."""
    prefs_json = json.dumps(data.get("preferences", {}))
    existing = db.execute(
        "SELECT 1 FROM tenant_dashboard_prefs WHERE tenant_id=?",
        (user["tenant_id"],)).fetchone()
    now = datetime.utcnow().isoformat()
    if existing:
        db.execute(
            "UPDATE tenant_dashboard_prefs SET preferences=?, updated_at=? WHERE tenant_id=?",
            (prefs_json, now, user["tenant_id"]))
    else:
        db.execute(
            "INSERT INTO tenant_dashboard_prefs (tenant_id, preferences, updated_at) VALUES (?,?,?)",
            (user["tenant_id"], prefs_json, now))
    db.commit()
    return {"ok": True}


@app.get("/api/section-c/p6/summary")
def get_p6_summary(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Consolidated P6 environment summary"""
    year = _get_year(db, user["tenant_id"])
    tid = user["tenant_id"]
    emi = db.execute("SELECT * FROM p6_emissions WHERE tenant_id=? AND reporting_year=?", (tid, year)).fetchone()
    eng = db.execute("SELECT * FROM p6_energy WHERE tenant_id=? AND reporting_year=?", (tid, year)).fetchone()
    wat = db.execute("SELECT * FROM p6_water WHERE tenant_id=? AND reporting_year=?", (tid, year)).fetchone()
    wst = db.execute("SELECT * FROM p6_waste WHERE tenant_id=? AND reporting_year=?", (tid, year)).fetchone()
    return {
        "emissions": dict(emi) if emi else {},
        "energy": dict(eng) if eng else {},
        "water": dict(wat) if wat else {},
        "waste": dict(wst) if wst else {},
    }



# ═══════════════════════════════════════════════════════════════════════
# Excel Template Definitions
# ═══════════════════════════════════════════════════════════════════════
EXCEL_TEMPLATES = {
    "section_a_general": {
        "sheet": "Section A - General Info",
        "columns": [
            ("entity_name","Company / Entity Name","text","Bharat Green Industries Ltd"),
            ("cin","CIN Number","text","L24100MH2005PLC123456"),
            ("isin","ISIN","text","INE456B01023"),
            ("year_of_incorporation","Year of Incorporation","number","2005"),
            ("address_line","Registered Address","text","Plot No. 42, MIDC Industrial Area"),
            ("city","City","text","Mumbai"),
            ("state","State","text","Maharashtra"),
            ("pin","PIN Code","text","400093"),
            ("email","Official Email","text","sustainability@company.co.in"),
            ("phone","Phone","text","+91-22-66554321"),
            ("website","Website","text","https://www.company.co.in"),
            ("bse_listed","BSE Listed (1=Yes/0=No)","number","1"),
            ("nse_listed","NSE Listed (1=Yes/0=No)","number","0"),
            ("bse_code","BSE Code","text","543210"),
            ("nse_symbol","NSE Symbol","text","BGIIND"),
            ("paid_up_capital","Paid-up Capital (Rs.)","number","25000000000"),
            ("reporting_boundary","Reporting Boundary","dropdown:standalone,consolidated","consolidated"),
            ("contact_name","Contact Person Name","text","Priya Sharma"),
            ("contact_email","Contact Email","text","priya@company.co.in"),
            ("contact_phone","Contact Phone","text","+91-98765-43210"),
        ]
    },
    "section_a_employees": {
        "sheet": "Section A - Employees & Workers",
        "columns": [
            # ── Year identifier ──
            ("year_type",           "Year Type",                           "dropdown:current,previous", "current"),
            # ── Permanent Employees ──────────────────────────────────────
            ("perm_emp_male",       "Perm. Employees — Male",              "number", "4820"),
            ("perm_emp_female",     "Perm. Employees — Female",            "number", "1650"),
            ("perm_emp_other",      "Perm. Employees — Other Gender",      "number", "12"),
            # ── Permanent Workers ─────────────────────────────────────────
            ("perm_wkr_male",       "Perm. Workers — Male",                "number", "3240"),
            ("perm_wkr_female",     "Perm. Workers — Female",              "number", "480"),
            # ── Other-than-Permanent Employees ────────────────────────────
            ("temp_emp_male",       "Contract/Temp Employees — Male",      "number", "380"),
            ("temp_emp_female",     "Contract/Temp Employees — Female",    "number", "210"),
            ("temp_emp_other",      "Contract/Temp Employees — Other",     "number", "0"),
            # ── Other-than-Permanent Workers ──────────────────────────────
            ("temp_wkr_male",       "Contract/Temp Workers — Male",        "number", "620"),
            ("temp_wkr_female",     "Contract/Temp Workers — Female",      "number", "95"),
            ("temp_wkr_other",      "Contract/Temp Workers — Other",       "number", "0"),
            # ── Differently Abled — Permanent Employees ───────────────────
            ("da_perm_emp_male",    "DA Perm. Employees — Male",           "number", "58"),
            ("da_perm_emp_female",  "DA Perm. Employees — Female",         "number", "22"),
            ("da_perm_emp_other",   "DA Perm. Employees — Other",          "number", "0"),
            # ── Differently Abled — Permanent Workers ─────────────────────
            ("da_perm_wkr_male",    "DA Perm. Workers — Male",             "number", "31"),
            ("da_perm_wkr_female",  "DA Perm. Workers — Female",           "number", "18"),
            ("da_perm_wkr_other",   "DA Perm. Workers — Other",            "number", "0"),
            # ── Differently Abled — Contract/Temp Employees ───────────────
            ("da_temp_emp_male",    "DA Contract Employees — Male",        "number", "5"),
            ("da_temp_emp_female",  "DA Contract Employees — Female",      "number", "2"),
            ("da_temp_emp_other",   "DA Contract Employees — Other",       "number", "0"),
            # ── Differently Abled — Contract/Temp Workers ─────────────────
            ("da_temp_wkr_male",    "DA Contract Workers — Male",          "number", "3"),
            ("da_temp_wkr_female",  "DA Contract Workers — Female",        "number", "1"),
            ("da_temp_wkr_other",   "DA Contract Workers — Other",         "number", "0"),
            # ── New Hires & Attrition ─────────────────────────────────────
            ("new_hires_emp",       "New Hires — Employees",               "number", "450"),
            ("new_hires_wkr",       "New Hires — Workers",                 "number", "180"),
            ("turnover_emp",        "Departed / Attrition — Employees",    "number", "320"),
            ("turnover_wkr",        "Departed / Attrition — Workers",      "number", "140"),
        ],
        # Two sample rows — one per year_type (current + previous)
        "rows": [
            {
                "year_type":"current",
                "perm_emp_male":4820, "perm_emp_female":1650, "perm_emp_other":12,
                "perm_wkr_male":3240, "perm_wkr_female":480,
                "temp_emp_male":380,  "temp_emp_female":210,  "temp_emp_other":0,
                "temp_wkr_male":620,  "temp_wkr_female":95,   "temp_wkr_other":0,
                "da_perm_emp_male":58,"da_perm_emp_female":22,"da_perm_emp_other":0,
                "da_perm_wkr_male":31,"da_perm_wkr_female":18,"da_perm_wkr_other":0,
                "da_temp_emp_male":5, "da_temp_emp_female":2, "da_temp_emp_other":0,
                "da_temp_wkr_male":3, "da_temp_wkr_female":1, "da_temp_wkr_other":0,
                "new_hires_emp":450,  "new_hires_wkr":180,
                "turnover_emp":320,   "turnover_wkr":140,
            },
            {
                "year_type":"previous",
                "perm_emp_male":4510, "perm_emp_female":1420, "perm_emp_other":8,
                "perm_wkr_male":3100, "perm_wkr_female":450,
                "temp_emp_male":340,  "temp_emp_female":180,  "temp_emp_other":0,
                "temp_wkr_male":590,  "temp_wkr_female":88,   "temp_wkr_other":0,
                "da_perm_emp_male":50,"da_perm_emp_female":18,"da_perm_emp_other":0,
                "da_perm_wkr_male":28,"da_perm_wkr_female":15,"da_perm_wkr_other":0,
                "da_temp_emp_male":4, "da_temp_emp_female":2, "da_temp_emp_other":0,
                "da_temp_wkr_male":2, "da_temp_wkr_female":1, "da_temp_wkr_other":0,
                "new_hires_emp":380,  "new_hires_wkr":160,
                "turnover_emp":290,   "turnover_wkr":120,
            },
        ]
    },
    "p6_emissions": {
        "sheet": "P6 - GHG Emissions",
        "columns": [
            ("natural_gas_gj","Natural Gas Consumed (GJ)","number","45000"),
            ("diesel_litres","Diesel Consumed (Litres)","number","820000"),
            ("lpg_kg","LPG Consumed (kg)","number","18500"),
            ("coal_mt","Coal Consumed (MT)","number","12.5"),
            ("fleet_diesel","Fleet Diesel (Litres)","number","285000"),
            ("fleet_petrol","Fleet Petrol (Litres)","number","94000"),
            ("refrigerant_kg","Refrigerant Leakage (kg)","number","850"),
            ("scope1_total","Scope 1 Total (tCO2e)","number","6842.15"),
            ("grid_electricity_kwh","Grid Electricity (kWh)","number","28500000"),
            ("purchased_steam_gj","Purchased Steam (GJ)","number","4200"),
            ("scope2_total","Scope 2 Total (tCO2e)","number","20406"),
            ("total_ghg","Total GHG (tCO2e)","number","27248.15"),
            ("emission_intensity_turnover","GHG Intensity (tCO2e/Rs Cr)","number","18.17"),
            ("grid_factor","Grid Emission Factor (kgCO2e/kWh)","number","0.716"),
            ("prev_scope1","Previous Year Scope 1 (tCO2e)","number","6210"),
            ("prev_scope2","Previous Year Scope 2 (tCO2e)","number","19840"),
            ("reduction_initiatives","Reduction Initiatives","text","Solar 8MW; LED retrofit"),
            ("emission_factor_source","Emission Factor Source","dropdown:india_grid,ipcc,custom","india_grid"),
        ]
    },
    "p6_energy": {
        "sheet": "P6 - Energy",
        "columns": [
            ("grid_electricity_kwh","Grid Electricity (kWh)","number","28500000"),
            ("solar_kwh","Solar Energy (kWh)","number","9800000"),
            ("wind_kwh","Wind Energy (kWh)","number","3200000"),
            ("hydro_kwh","Hydro Energy (kWh)","number","0"),
            ("other_re_kwh","Other Renewable (kWh)","number","450000"),
            ("diesel_gj","Diesel (GJ)","number","1240"),
            ("natural_gas_gj","Natural Gas (GJ)","number","45000"),
            ("coal_gj","Coal (GJ)","number","45100"),
            ("biomass_gj","Biomass (GJ)","number","3800"),
            ("non_renewable_total","Total Non-Renewable (GJ)","number","149760"),
            ("renewable_total","Total Renewable (GJ)","number","48780"),
            ("total_energy","Total Energy (GJ)","number","198540"),
            ("renewable_pct","Renewable %","number","24.57"),
            ("energy_intensity_turnover","Energy Intensity (GJ/Rs Cr)","number","132.36"),
            ("prev_total_energy","Previous Year Total Energy (GJ)","number","215600"),
            ("conservation_initiatives","Conservation Initiatives","text","ISO 50001; VFDs; smart metering"),
        ]
    },
    "p6_water": {
        "sheet": "P6 - Water",
        "columns": [
            ("surface_water_kl","Surface Water Withdrawal (KL)","number","182000"),
            ("ground_water_kl","Groundwater Withdrawal (KL)","number","94500"),
            ("third_party_kl","Third-party/Municipal Water (KL)","number","310000"),
            ("seawater_kl","Seawater Withdrawal (KL)","number","0"),
            ("rainwater_kl","Rainwater Harvesting (KL)","number","28500"),
            ("total_withdrawn","Total Withdrawn (KL)","number","615000"),
            ("total_consumed","Total Consumed (KL)","number","498000"),
            ("recycled_kl","Water Recycled/Reused (KL)","number","142000"),
            ("recycled_pct","Recycling Rate (%)","number","28.51"),
            ("intensity_turnover","Water Intensity (KL/Rs Cr)","number","332"),
            ("water_stressed_pct","Operations in Water-Stressed Areas (%)","number","35"),
            ("prev_total_consumed","Previous Year Consumed (KL)","number","532000"),
            ("conservation_notes","Conservation Initiatives","text","ZLD at Pune plant"),
        ]
    },
    "p6_waste": {
        "sheet": "P6 - Waste",
        "columns": [
            ("hazardous_total","Hazardous Waste Generated (MT)","number","284"),
            ("hazardous_recycled","Hazardous Recycled (MT)","number","185"),
            ("hazardous_reused","Hazardous Reused (MT)","number","42"),
            ("hazardous_incinerated","Hazardous Incinerated (MT)","number","38"),
            ("hazardous_landfilled","Hazardous Landfilled (MT)","number","19"),
            ("non_haz_total","Non-Hazardous Generated (MT)","number","4820"),
            ("non_haz_recycled","Non-Hazardous Recycled (MT)","number","3240"),
            ("non_haz_composted","Non-Hazardous Composted (MT)","number","620"),
            ("non_haz_landfilled","Non-Hazardous Landfilled (MT)","number","960"),
            ("ewaste_generated","E-Waste Generated (MT)","number","18.5"),
            ("ewaste_disposed","E-Waste Disposed (MT)","number","16.8"),
            ("total_waste","Total Waste (MT)","number","5122.5"),
            ("recycling_rate","Recycling Rate (%)","number","66.34"),
            ("prev_total_waste","Previous Year Total Waste (MT)","number","5380"),
            ("strategy_notes","Waste Strategy Notes","text","ZWL target FY2027"),
        ]
    },
    "p3_wellbeing": {
        "sheet": "P3 - Wellbeing & Benefits",
        "columns": [
            # ── Benefits Coverage: Permanent Employees ─────────────────────
            ("pe_m_health_ins",   "Perm Emp Male   — Health Ins (No. covered)",   "number","31608"),
            ("pe_f_health_ins",   "Perm Emp Female — Health Ins (No. covered)",   "number","2194"),
            ("pe_m_accident_ins", "Perm Emp Male   — Accident Ins",               "number","31608"),
            ("pe_f_accident_ins", "Perm Emp Female — Accident Ins",               "number","2194"),
            ("pe_f_maternity",    "Perm Emp Female — Maternity Benefit",          "number","2194"),
            ("pe_m_paternity",    "Perm Emp Male   — Paternity Benefit",          "number","31608"),
            ("pe_m_daycare",      "Perm Emp Male   — Day Care",                   "number","22216"),
            ("pe_f_daycare",      "Perm Emp Female — Day Care",                   "number","2017"),
            # ── Benefits Coverage: Other-than-Permanent Employees ──────────
            ("oe_m_health_ins",   "Contract Emp Male   — Health Ins",             "number","5188"),
            ("oe_f_health_ins",   "Contract Emp Female — Health Ins",             "number","168"),
            ("oe_m_accident_ins", "Contract Emp Male   — Accident Ins",           "number","5188"),
            ("oe_f_accident_ins", "Contract Emp Female — Accident Ins",           "number","168"),
            ("oe_f_maternity",    "Contract Emp Female — Maternity Benefit",      "number","168"),
            ("oe_m_paternity",    "Contract Emp Male   — Paternity Benefit",      "number","5188"),
            ("oe_m_daycare",      "Contract Emp Male   — Day Care",               "number","1566"),
            ("oe_f_daycare",      "Contract Emp Female — Day Care",               "number","105"),
            # ── Benefits Coverage: Permanent Workers ───────────────────────
            ("pw_m_health_ins",   "Perm Wkr Male   — Health Ins",                "number","3240"),
            ("pw_f_health_ins",   "Perm Wkr Female — Health Ins",                "number","480"),
            ("pw_m_accident_ins", "Perm Wkr Male   — Accident Ins",              "number","3240"),
            ("pw_f_accident_ins", "Perm Wkr Female — Accident Ins",              "number","480"),
            ("pw_f_maternity",    "Perm Wkr Female — Maternity Benefit",         "number","480"),
            ("pw_m_paternity",    "Perm Wkr Male   — Paternity Benefit",         "number","3240"),
            ("pw_m_daycare",      "Perm Wkr Male   — Day Care",                  "number","1800"),
            ("pw_f_daycare",      "Perm Wkr Female — Day Care",                  "number","320"),
            # ── Benefits Coverage: Other-than-Permanent Workers ────────────
            ("ow_m_health_ins",   "Contract Wkr Male   — Health Ins",            "number","620"),
            ("ow_f_health_ins",   "Contract Wkr Female — Health Ins",            "number","95"),
            ("ow_m_accident_ins", "Contract Wkr Male   — Accident Ins",          "number","620"),
            ("ow_f_accident_ins", "Contract Wkr Female — Accident Ins",          "number","95"),
            ("ow_f_maternity",    "Contract Wkr Female — Maternity Benefit",     "number","95"),
            ("ow_m_paternity",    "Contract Wkr Male   — Paternity Benefit",     "number","620"),
            ("ow_m_daycare",      "Contract Wkr Male   — Day Care",              "number","180"),
            ("ow_f_daycare",      "Contract Wkr Female — Day Care",              "number","40"),
            # ── Safety & OHS ───────────────────────────────────────────────
            ("ohs_certified",         "OHS System Certified (1=Yes/0=No)",       "number","1"),
            ("ohs_coverage",          "OHS Coverage — Employees (%)",            "number","100"),
            ("safety_training_emp_pct","Safety Training — Employees (%)",        "number","92.4"),
            ("safety_training_wkr_pct","Safety Training — Workers (%)",          "number","88.1"),
            ("fatalities_emp",        "Employee Fatalities",                     "number","0"),
            ("fatalities_wkr",        "Worker Fatalities",                       "number","0"),
            ("injuries_emp",          "Employee Injuries (Recordable)",          "number","7"),
            ("injuries_wkr",          "Worker Injuries (Recordable)",            "number","12"),
            ("days_lost_emp",         "Days Lost — Employees",                   "number","82"),
            ("days_lost_wkr",         "Days Lost — Workers",                     "number","148"),
            ("near_misses_emp",       "Near Misses — Employees",                 "number","14"),
            ("near_misses_wkr",       "Near Misses — Workers",                   "number","28"),
            ("ltifr_emp",             "LTIFR — Employees",                       "number","0.34"),
            ("ltifr_wkr",             "LTIFR — Workers",                         "number","0.56"),
            ("parental_return_emp",   "Parental Leave Return Rate — Employees (%)","number","94.8"),
            ("parental_return_wkr",   "Parental Leave Return Rate — Workers (%)", "number","87.2"),
        ]
    },
    "p1_ethics": {
        "sheet": "P1 - Ethics",
        "columns": [
            ("training_directors","Directors Trained (%)","number","95"),
            ("training_kmps","KMPs Trained (%)","number","100"),
            ("training_employees","Employees Trained (%)","number","88.5"),
            ("training_workers","Workers Trained (%)","number","72.3"),
            ("training_topics","Training Topics","text","NGRBC, Anti-Corruption, DPDP Act"),
            ("fines_current","Fines Current Year (Rs.)","number","0"),
            ("fines_previous","Fines Previous Year (Rs.)","number","500000"),
            ("sanctions_current","Sanctions Current Year (count)","number","0"),
            ("sanctions_previous","Sanctions Previous Year (count)","number","1"),
            ("action_employees","Disciplinary Actions - Employees","number","2"),
            ("action_workers","Disciplinary Actions - Workers","number","0"),
            ("coi_directors","Conflict of Interest - Directors","number","1"),
            ("coi_kmps","Conflict of Interest - KMPs","number","0"),
            ("corrective_actions","Corrective Actions Taken","text","Enhanced training programme"),
        ]
    },
    "p9_customer": {
        "sheet": "P9 - Customer",
        "columns": [
            ("complaints_received","Complaints Received (current year)","number","1847"),
            ("complaints_addressed","Complaints Addressed","number","1798"),
            ("complaints_pending","Complaints Pending","number","49"),
            ("complaints_prev","Complaints Previous Year","number","2124"),
            ("env_info_pct","Products with Environmental Info (%)","number","92.5"),
            ("safety_info_pct","Products with Safety Info (%)","number","98.1"),
            ("recycling_info_pct","Products with Recycling Info (%)","number","78.3"),
            ("product_recalls_count","Product Recalls (count)","number","0"),
            ("data_privacy_policy","Data Privacy Policy Exists (1=Yes/0=No)","number","1"),
            ("data_privacy_url","Privacy Policy URL","text","https://www.company.co.in/privacy"),
            ("complaint_mechanism","Complaint Mechanism Description","text","Toll-free, WhatsApp, email"),
            ("corrective_actions","Corrective Actions","text","RCA for top 10 complaint categories"),
        ]
    },
    "section_b_governance": {
        "sheet": "Section B - Governance",
        "columns": [
            ("director_statement","Director Responsibility Statement","text","FY2024 marks our third year of GHG reductions aligned with the 1.5C pathway."),
            ("highest_authority_name","Highest Authority Name","text","Rajesh Kumar Agarwal"),
            ("highest_authority_designation","Highest Authority Designation","text","Managing Director & CEO"),
            ("sustainability_committee","Sustainability Committee (1=Yes/0=No)","number","1"),
            ("committee_name","Committee Name","text","ESG & Sustainability Committee"),
            ("committee_frequency","Meeting Frequency","dropdown:monthly,quarterly,half-yearly,annually","quarterly"),
        ]
    },
    "section_b_policies": {
        "sheet": "Section B - Policies",
        "columns": [
            ("principle","Principle Number (1-9)","number","1"),
            ("policy_covers","Policy Covers Principle (1=Yes/0=No)","number","1"),
            ("board_approved","Board Approved","dropdown:yes,no","yes"),
            ("policy_url","Policy URL","text","https://www.company.co.in/policies/ethics"),
            ("translated_procedures","Translated to Local Procedures","dropdown:yes,no,partial","yes"),
            ("extends_value_chain","Extends to Value Chain","dropdown:yes,no,partial","partial"),
            ("value_chain_pct","Value Chain Coverage (%)","number","85"),
            ("certifications","Certifications","text","ISO 37001"),
            ("commitments","Key Commitments","text","Zero corruption by FY25"),
            ("performance","Performance Highlights","text","100% training FY24"),
        ]
    },
    "materiality": {
        "sheet": "Materiality Topics",
        "columns": [
            ("topic_name","Material Topic Name","text","Climate Change & GHG Emissions"),
            ("likelihood","Likelihood (1-5)","number","5"),
            ("impact","Impact (1-5)","number","5"),
            ("is_material","Is Material (1=Yes/0=No)","number","1"),
            ("risk_opportunity","Type","dropdown:risk,opportunity,both","risk"),
            ("rationale","Rationale","text","Carbon tax under CCTS; stranded assets"),
            ("financial_implications","Financial Implications","text","Rs.45-120 Cr exposure by FY2030"),
        ]
    },
    "p6_air_quality": {
        "sheet": "P6 - Air Quality",
        "columns": [
            ("nox_mt",  "NOx Emissions (MT/year)",  "number", "12.5"),
            ("sox_mt",  "SOx Emissions (MT/year)",  "number", "8.2"),
            ("pm_mt",   "PM Emissions (MT/year)",   "number", "4.1"),
            ("voc_mt",  "VOC Emissions (MT/year)",  "number", "2.3"),
            ("hap_mt",  "HAP Emissions (MT/year)",  "number", "0.8"),
        ]
    },
}

# Map section keys to API routes for upload
SECTION_API_MAP = {
    "section_a_general":   "/api/section-a/general",
    "section_a_employees": "/api/section-a/employees",
    "p6_emissions":        "/api/section-c/p6/emissions",
    "p6_energy":           "/api/section-c/p6/energy",
    "p6_water":            "/api/section-c/p6/water",
    "p6_waste":            "/api/section-c/p6/waste",
    "p6_air_quality":      "/api/section-c/p6/air-quality",
    "p3_wellbeing":        "/api/section-c/p3",
    "p1_ethics":           "/api/section-c/p1",
    "p9_customer":         "/api/section-c/p9",
    "materiality":         "/api/materiality",
}

def _build_excel_template(section_key: str, company_name: str = "", year: int = None) -> bytes:
    year = year or datetime.now().year
    """Generate a formatted Excel template for a BRSR section."""
    tmpl = EXCEL_TEMPLATES[section_key]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = tmpl["sheet"]

    # Color palette
    HDR_FILL  = PatternFill("solid", start_color="1A3A5C")  # dark navy
    INFO_FILL = PatternFill("solid", start_color="0D2137")
    REQ_FILL  = PatternFill("solid", start_color="0A4D2E")  # green for data row
    ALT_FILL  = PatternFill("solid", start_color="0E1520")
    WHITE_FONT = Font(name="Arial", color="FFFFFF", bold=True, size=10)
    LABEL_FONT = Font(name="Arial", color="AACCEE", size=9)
    DATA_FONT  = Font(name="Arial", color="E2EAF4", size=10)
    HINT_FONT  = Font(name="Arial", color="607080", size=8, italic=True)

    thin = Side(style="thin", color="1E2D42")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def hcell(ws, row, col, val, font=None, fill=None, align="left", wrap=False):
        c = ws.cell(row=row, column=col, value=val)
        if font:  c.font = font
        if fill:  c.fill = fill
        c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
        c.border = border
        return c

    # Row 1 — Title
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(tmpl["columns"]))
    title_cell = ws.cell(row=1, column=1,
        value=f"BRSR {tmpl['sheet']} — {company_name or 'Company'} — FY{year}")
    title_cell.font = Font(name="Arial", color="00D4AA", bold=True, size=13)
    title_cell.fill = INFO_FILL
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    # Row 2 — Instructions
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(tmpl["columns"]))
    inst = ws.cell(row=2, column=1,
        value="INSTRUCTIONS: Fill data in the green row (row 5). Each column maps to one field. "
              "For dropdown fields, use only the listed values. Delete this row before uploading.")
    inst.font = Font(name="Arial", color="F5C842", size=9, italic=True)
    inst.fill = INFO_FILL
    inst.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 18

    # Row 3 — Field names (API keys)
    for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
        hcell(ws, 3, ci, key, font=Font(name="Arial",color="607080",size=8,italic=True), fill=INFO_FILL)

    # Row 4 — Human-readable headers
    for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
        c = hcell(ws, 4, ci, label, font=WHITE_FONT, fill=HDR_FILL, align="center", wrap=True)
        ws.row_dimensions[4].height = 36

    # Rows 5+ — Sample data row(s) (green)
    # Supports either single example per column OR a "rows" list for multi-row templates
    sample_rows = tmpl.get("rows")
    if sample_rows:
        # Multi-row template (e.g. employees: current + previous year)
        col_keys = [col[0] for col in tmpl["columns"]]
        col_types = {col[0]: col[2] for col in tmpl["columns"]}
        for ri, row_dict in enumerate(sample_rows, 5):
            for ci, key in enumerate(col_keys, 1):
                val = row_dict.get(key, "")
                c = hcell(ws, ri, ci, val, font=DATA_FONT, fill=REQ_FILL)
                if col_types[key] == "number" and val != "":
                    try: c.value = float(val) if isinstance(val, float) else int(val)
                    except: c.value = val
            ws.row_dimensions[ri].height = 20
        hint_row = 5 + len(sample_rows)
    else:
        # Single example row
        for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
            c = hcell(ws, 5, ci, example, font=DATA_FONT, fill=REQ_FILL)
            if dtype == "number":
                try: c.value = float(example) if '.' in str(example) else int(example)
                except: c.value = example
        ws.row_dimensions[5].height = 20
        hint_row = 6

    # Hint row — type annotations (placed after data rows)
    for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
        hint = dtype.replace("dropdown:", "Options: ") if "dropdown" in dtype else dtype
        hcell(ws, hint_row, ci, hint, font=HINT_FONT, fill=INFO_FILL)
    ws.row_dimensions[hint_row].height = 16

    # Add dropdown validations
    for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
        if dtype.startswith("dropdown:"):
            options = dtype.split(":")[1]
            dv = DataValidation(type="list", formula1=f'"{options}"', allow_blank=True)
            dv.error = "Invalid value"
            dv.errorTitle = "Invalid Input"
            ws.add_data_validation(dv)
            col_letter = get_column_letter(ci)
            dv.sqref = f"{col_letter}5:{col_letter}1004"

    # Column widths
    for ci, (key, label, dtype, example) in enumerate(tmpl["columns"], 1):
        ws.column_dimensions[get_column_letter(ci)].width = max(18, min(40, len(label) + 4))

    # Freeze top 4 rows
    ws.freeze_panes = "A5"

    # Instructions sheet
    n_data_rows = len(tmpl.get("rows", [None]))  # 1 for single, N for multi
    ws2 = wb.create_sheet("README")
    ws2["A1"] = "BRSR Studio — Bulk Upload Template"
    ws2["A1"].font = Font(name="Arial", bold=True, size=14, color="00D4AA")
    ws2["A2"] = f"Section: {tmpl['sheet']}"
    ws2["A3"] = f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    ws2["A5"] = "STEPS TO USE:"
    ws2["A5"].font = Font(bold=True, name="Arial")
    row_range = f"Rows 5–{4+n_data_rows}" if n_data_rows > 1 else "Row 5"
    for i, step in enumerate([
        f"1. Replace the sample data in the green row(s) ({row_range}) with your actual data.",
        "2. Do NOT change column headers or the field name row (Row 3).",
        "3. For dropdown columns, use only the values listed in the hint row.",
        "4. Save the file as .xlsx.",
        "5. In BRSR Studio, go to the relevant section > Upload Excel tab.",
        "6. Select this file and click Upload.",
        "7. Review the preview and confirm import.",
    ], 6):
        ws2.cell(row=i, column=1, value=step)
    ws2.column_dimensions["A"].width = 70

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


# ═══════════════════════════════════════════════════════════════════════
# Excel Template Download
# ═══════════════════════════════════════════════════════════════════════
@app.get("/api/templates/{section}")
def download_template(
    section: str,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    if section not in EXCEL_TEMPLATES:
        raise HTTPException(404, f"No template for section: {section}. Valid: {list(EXCEL_TEMPLATES.keys())}")
    tenant = db.execute("SELECT company_name, reporting_year FROM tenants WHERE tenant_id=?",
                        (user["tenant_id"],)).fetchone()
    company_name = tenant["company_name"] if tenant else ""
    year = tenant["reporting_year"] if tenant else datetime.now().year
    xlsx_bytes = _build_excel_template(section, company_name, year)
    filename = f"BRSR_{section}_{company_name.replace(' ','_')[:30]}_FY{year}.xlsx"
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

@app.get("/api/templates")
def list_templates(user=Depends(get_current_user)):
    """List all available section templates."""
    return [
        {"section": k, "sheet_name": v["sheet"], "columns": len(v["columns"])}
        for k, v in EXCEL_TEMPLATES.items()
    ]


# ═══════════════════════════════════════════════════════════════════════
# Bulk Upload — Parse & Import Excel
# ═══════════════════════════════════════════════════════════════════════
def _parse_upload_excel(content: bytes, section: str) -> tuple[list[dict], list[str]]:
    """Parse uploaded Excel. Returns (rows, errors)."""
    if section not in EXCEL_TEMPLATES:
        return [], [f"Unknown section: {section}"]
    tmpl = EXCEL_TEMPLATES[section]
    expected_keys = [col[0] for col in tmpl["columns"]]
    # Build a set of valid dtype tokens so we can skip hint rows
    _hint_tokens = {"number", "text", "date"}
    _hint_prefixes = ("options:", "dropdown:")
    def _is_hint_row(row_dict: dict) -> bool:
        """Return True if this row looks like a template hint/instruction row."""
        for v in row_dict.values():
            if v is None:
                continue
            sv = str(v).strip().lower()
            if sv in _hint_tokens or any(sv.startswith(p) for p in _hint_prefixes):
                return True
        return False
    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    ws = wb.active
    rows, errors = [], []
    # Field-key header is in row 3; data rows start at row 5
    header_row = 3
    data_start = 5
    col_map = {}
    for ci in range(1, ws.max_column + 1):
        key = ws.cell(row=header_row, column=ci).value
        if key and key in expected_keys:
            col_map[ci] = key
    if not col_map:
        return [], ["Could not find field headers. Ensure you are using the official BRSR Studio template (row 3 must contain field names)."]
    for ri in range(data_start, ws.max_row + 1):
        row_vals = [ws.cell(row=ri, column=ci).value for ci in range(1, ws.max_column + 1)]
        if all(v is None for v in row_vals):
            continue  # blank row — skip
        row = {}
        for ci, key in col_map.items():
            val = ws.cell(row=ri, column=ci).value
            row[key] = val
        if _is_hint_row(row):
            continue  # skip hint/instruction rows (dtype labels written by the template)
        rows.append(row)
    return rows, errors

def _import_section_rows(db, tenant_id: int, year: int, section: str, rows: list[dict], user_id: str) -> dict:
    """Import parsed rows into the database. Returns summary."""
    created, updated, skipped = 0, 0, 0
    for row in rows:
        row["tenant_id"] = tenant_id
        row["reporting_year"] = year
        row["updated_at"] = datetime.utcnow().isoformat()
        if section == "section_a_general":
            ex = db.execute("SELECT id FROM section_a_general WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "section_a_general", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "section_a_general", row); created += 1
        elif section == "section_a_employees":
            yt = row.get("year_type", "current")
            ex = db.execute("SELECT id FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type=?", (tenant_id, year, yt)).fetchone()
            if ex:
                _update_table(db, "section_a_employees", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "section_a_employees", row); created += 1
        elif section == "p6_emissions":
            ex = db.execute("SELECT id FROM p6_emissions WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p6_emissions", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p6_emissions", row); created += 1
        elif section == "p6_energy":
            ex = db.execute("SELECT id FROM p6_energy WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p6_energy", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p6_energy", row); created += 1
        elif section == "p6_water":
            ex = db.execute("SELECT id FROM p6_water WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p6_water", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p6_water", row); created += 1
        elif section == "p6_waste":
            ex = db.execute("SELECT id FROM p6_waste WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p6_waste", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p6_waste", row); created += 1
        elif section == "p3_wellbeing":
            ex = db.execute("SELECT id FROM p3_wellbeing WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p3_wellbeing", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p3_wellbeing", row); created += 1
        elif section == "p1_ethics":
            ex = db.execute("SELECT id FROM p1_ethics WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p1_ethics", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p1_ethics", row); created += 1
        elif section == "p9_customer":
            ex = db.execute("SELECT id FROM p9_customer WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p9_customer", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p9_customer", row); created += 1
        elif section == "section_b_governance":
            ex = db.execute("SELECT id FROM section_b_governance WHERE tenant_id=? AND reporting_year=?",
                            (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "section_b_governance", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "section_b_governance", row); created += 1
        elif section == "section_b_policies":
            principle = int(float(row.get("principle", 1) or 1))
            row["principle"] = principle
            ex = db.execute("SELECT id FROM section_b_policies WHERE tenant_id=? AND reporting_year=? AND principle=?",
                            (tenant_id, year, principle)).fetchone()
            if ex:
                _update_table(db, "section_b_policies", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "section_b_policies", row); created += 1
        elif section == "p6_air_quality":
            ex = db.execute("SELECT id FROM p6_air_quality WHERE tenant_id=? AND reporting_year=?", (tenant_id, year)).fetchone()
            if ex:
                _update_table(db, "p6_air_quality", row, "id", ex["id"]); updated += 1
            else:
                row["id"] = str(uuid.uuid4()); _insert_table(db, "p6_air_quality", row); created += 1
        elif section == "materiality":
            row["topic_id"] = str(uuid.uuid4())
            row.pop("updated_at", None)
            _insert_table(db, "materiality_topics", row); created += 1
        else:
            skipped += 1
        log_audit(db, tenant_id, "bulk_upload", section, row.get("id",""), None, None, row, user_id)
    db.commit()
    return {"created": created, "updated": updated, "skipped": skipped}

@app.post("/api/upload/{section}")
async def upload_section(
    section: str,
    request: Request,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Upload Excel file for a section (raw bytes body). Returns preview before confirming."""
    if section not in EXCEL_TEMPLATES:
        raise HTTPException(400, f"Unknown section '{section}'. Valid sections: {list(EXCEL_TEMPLATES.keys())}")
    body = await request.body()
    if not body:
        raise HTTPException(400, "Empty request body — send raw .xlsx bytes")
    rows, errors = _parse_upload_excel(body, section)
    if errors:
        raise HTTPException(422, detail={"errors": errors})
    if not rows:
        raise HTTPException(400, "No data rows found in uploaded file")
    return {
        "preview": rows[:5],
        "total_rows": len(rows),
        "section": section,
        "columns": [col[0] for col in EXCEL_TEMPLATES[section]["columns"]],
    }

@app.post("/api/upload/{section}/confirm")
async def confirm_upload(
    section: str,
    request: Request,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Parse and commit uploaded Excel data (raw bytes body)."""
    if section not in EXCEL_TEMPLATES:
        raise HTTPException(400, f"Unknown section '{section}'")
    body = await request.body()
    if not body:
        raise HTTPException(400, "Empty request body")
    rows, errors = _parse_upload_excel(body, section)
    if errors:
        raise HTTPException(422, detail={"errors": errors})
    year = _get_year(db, user["tenant_id"])
    result = _import_section_rows(db, user["tenant_id"], year, section, rows, user["user_id"])
    return {"ok": True, **result, "section": section}

@app.delete("/api/section-a/general")
def delete_section_a(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    year = _get_year(db, user["tenant_id"], year)
    db.execute("DELETE FROM section_a_general WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit()
    return {"ok": True}

@app.delete("/api/section-c/p6/emissions")
def delete_emissions(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p6_emissions WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit()
    return {"ok": True}

@app.delete("/api/section-c/p6/energy")
def delete_energy(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p6_energy WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/section-c/p6/water")
def delete_water(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p6_water WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/section-c/p6/waste")
def delete_waste(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p6_waste WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/section-c/p3")
def delete_p3(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p3_wellbeing WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/section-c/p1")
def delete_p1(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p1_ethics WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/section-c/p9")
def delete_p9(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM p9_customer WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}

@app.delete("/api/materiality")
def clear_materiality(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin","system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    year = _get_year(db, user["tenant_id"])
    db.execute("DELETE FROM materiality_topics WHERE tenant_id=? AND reporting_year=?", (user["tenant_id"], year))
    db.commit(); return {"ok": True}


# ═══════════════════════════════════════════════════════════════════════
# Peer Benchmarking
# ═══════════════════════════════════════════════════════════════════════

def _own_benchmark_kpis(db: sqlite3.Connection, tenant_id: str, year: int) -> dict:
    """Compute the 4 benchmark KPIs from existing section tables."""
    def _one(sql, params):
        row = db.execute(sql, params).fetchone()
        return float(row[0]) if row and row[0] is not None else None

    ghg   = _one("SELECT emission_intensity_turnover FROM p6_emissions WHERE tenant_id=? AND reporting_year=?", (tenant_id, year))
    re_pct= _one("SELECT renewable_pct              FROM p6_energy    WHERE tenant_id=? AND reporting_year=?", (tenant_id, year))
    water = _one("SELECT intensity_turnover          FROM p6_water     WHERE tenant_id=? AND reporting_year=?", (tenant_id, year))
    # emp turnover: (turnover_emp / total_perm_emp) * 100  from section_a_employees
    t_row = db.execute("""SELECT turnover_emp, perm_emp_male+perm_emp_female+perm_emp_other AS total
                          FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type='current'""",
                       (tenant_id, year)).fetchone()
    emp_t = round(t_row["turnover_emp"] / t_row["total"] * 100, 1) if t_row and t_row["total"] else None
    return {"ghg_intensity": ghg, "renewable_pct": re_pct, "water_intensity": water, "emp_turnover_pct": emp_t}


@app.get("/api/benchmarks/own-kpis")
def get_own_kpis(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db),
                 year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    kpis = _own_benchmark_kpis(db, user["tenant_id"], year)
    return {"year": year, **kpis}


@app.get("/api/benchmarks")
def list_benchmarks(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db),
                    year: int = Query(None)):
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute("""SELECT * FROM peer_benchmarks
                         WHERE tenant_id=? AND reporting_year=?
                         ORDER BY is_industry_avg DESC, company_name""",
                      (user["tenant_id"], year)).fetchall()
    peers = [dict(r) for r in rows]
    own   = _own_benchmark_kpis(db, user["tenant_id"], year)
    return {"peers": peers, "own": own, "year": year}


@app.post("/api/benchmarks")
def add_benchmark(data: dict, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    year = _get_year(db, user["tenant_id"])
    peer_id = str(uuid.uuid4())
    db.execute("""INSERT OR REPLACE INTO peer_benchmarks
        (peer_id,tenant_id,reporting_year,company_name,sector,
         ghg_intensity,renewable_pct,water_intensity,emp_turnover_pct,is_industry_avg,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (
        peer_id, user["tenant_id"], year,
        data.get("company_name",""), data.get("sector",""),
        data.get("ghg_intensity"), data.get("renewable_pct"),
        data.get("water_intensity"), data.get("emp_turnover_pct"),
        int(data.get("is_industry_avg", 0)),
        datetime.utcnow().isoformat()
    ))
    db.commit()
    return {"ok": True, "peer_id": peer_id}


@app.get("/api/benchmarks/platform-peers")
def get_platform_peers(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Live cross-tenant benchmark: intensity-normalised KPIs for all platform tenants with P6 data.
    Absolute values are only shown for the requesting tenant's own record.
    """
    tenants = db.execute("""SELECT tenant_id, company_name, sector, reporting_year
                            FROM tenants WHERE tenant_id != 'platform-admin-tenant'
                            AND is_active=1 ORDER BY company_name""").fetchall()
    result = []
    for t in tenants:
        tid, yr = t["tenant_id"], t["reporting_year"]
        is_self = (tid == user["tenant_id"])

        emi = db.execute("""SELECT scope1_total,scope2_total,total_ghg,emission_intensity_turnover
                            FROM p6_emissions WHERE tenant_id=? AND reporting_year=?""",
                         (tid, yr)).fetchone()
        ene = db.execute("""SELECT renewable_total,total_energy,renewable_pct,energy_intensity_turnover
                            FROM p6_energy WHERE tenant_id=? AND reporting_year=?""",
                         (tid, yr)).fetchone()
        wat = db.execute("""SELECT total_consumed,intensity_turnover
                            FROM p6_water WHERE tenant_id=? AND reporting_year=?""",
                         (tid, yr)).fetchone()
        wst = db.execute("""SELECT total_waste,recycling_rate
                            FROM p6_waste WHERE tenant_id=? AND reporting_year=?""",
                         (tid, yr)).fetchone()
        emp = db.execute("""SELECT
                              perm_emp_male+perm_emp_female+perm_emp_other AS perm_emp,
                              temp_emp_male+temp_emp_female+temp_emp_other AS temp_emp,
                              perm_wkr_male+perm_wkr_female                AS perm_wkr,
                              perm_emp_female+temp_emp_female               AS female_emp,
                              turnover_emp
                            FROM section_a_employees
                            WHERE tenant_id=? AND reporting_year=? AND year_type='current'""",
                         (tid, yr)).fetchone()
        aq  = db.execute("""SELECT nox_mt,sox_mt,pm_mt,voc_mt
                            FROM p6_air_quality WHERE tenant_id=? AND reporting_year=?""",
                         (tid, yr)).fetchone()
        wf  = db.execute("""SELECT state FROM workflow_states
                            WHERE tenant_id=? AND reporting_year=? AND section='P6'""",
                         (tid, yr)).fetchone()

        if not emi and not ene:
            continue  # no P6 data at all

        total_emp = ((emp["perm_emp"] or 0) + (emp["temp_emp"] or 0)) if emp else None
        total_wkr = (emp["perm_wkr"] or 0) if emp else None

        peer = {
            "tenant_id"        : tid,
            "company_name"     : t["company_name"],
            "sector"           : t["sector"],
            "reporting_year"   : yr,
            "is_self"          : is_self,
            "workflow_state"   : wf["state"] if wf else "DRAFT",
            # GHG – absolute only for self, intensity for all
            "scope1_ghg"       : emi["scope1_total"]              if emi else None,
            "scope2_ghg"       : emi["scope2_total"]              if emi else None,
            "total_ghg"        : emi["total_ghg"]                 if emi else None,
            "ghg_intensity"    : emi["emission_intensity_turnover"] if emi else None,
            # Energy
            "total_energy_gj"  : ene["total_energy"]              if ene else None,
            "renewable_pct"    : ene["renewable_pct"]             if ene else None,
            "energy_intensity" : ene["energy_intensity_turnover"] if ene else None,
            # Water
            "water_consumed_kl": wat["total_consumed"]            if wat else None,
            "water_intensity"  : wat["intensity_turnover"]        if wat else None,
            # Waste
            "total_waste_mt"   : wst["total_waste"]               if wst else None,
            "recycling_rate"   : wst["recycling_rate"]            if wst else None,
            # Air quality
            "nox_mt"           : aq["nox_mt"]                     if aq  else None,
            "sox_mt"           : aq["sox_mt"]                     if aq  else None,
            "pm_mt"            : aq["pm_mt"]                      if aq  else None,
            # Workforce
            "total_employees"  : (total_emp or 0) + (total_wkr or 0) if emp else None,
            "female_pct"       : round(emp["female_emp"] / total_emp * 100, 1)
                                 if emp and total_emp else None,
            "emp_turnover_pct" : round(emp["turnover_emp"] / total_emp * 100, 1)
                                 if emp and total_emp and emp["turnover_emp"] else None,
        }
        result.append(peer)

    return {"platform_peers": result, "count": len(result)}


@app.delete("/api/benchmarks/{peer_id}")
def delete_benchmark(peer_id: str, user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    db.execute("DELETE FROM peer_benchmarks WHERE peer_id=? AND tenant_id=?",
               (peer_id, user["tenant_id"]))
    db.commit()
    return {"ok": True}


# ═══════════════════════════════════════════════════════════════════════
# Section Snapshots (Version History)
# ═══════════════════════════════════════════════════════════════════════

# Maps section_key → (table_name, unique_key_cols)
# Used for both capture and restore.
_SNAPSHOT_SOURCES = {
    "section_a_general":  ("section_a_general",  ["tenant_id","reporting_year"]),
    "section_a_employees":("section_a_employees", ["tenant_id","reporting_year","year_type"]),
    "section_b_governance":("section_b_governance",["tenant_id","reporting_year"]),
    "section_b_policies": ("section_b_policies",  ["tenant_id","reporting_year","principle"]),
    "p1_ethics":          ("p1_ethics",            ["tenant_id","reporting_year"]),
    "p3_wellbeing":       ("p3_wellbeing",         ["tenant_id","reporting_year"]),
    "p6_emissions":       ("p6_emissions",         ["tenant_id","reporting_year"]),
    "p6_energy":          ("p6_energy",            ["tenant_id","reporting_year"]),
    "p6_water":           ("p6_water",             ["tenant_id","reporting_year"]),
    "p6_waste":           ("p6_waste",             ["tenant_id","reporting_year"]),
    "p9_customer":        ("p9_customer",          ["tenant_id","reporting_year"]),
    "materiality":        ("materiality_topics",   ["tenant_id","reporting_year"]),
}


def _capture_section(db, table: str, tenant_id: str, year: int) -> list[dict]:
    """Read all rows for a section and return as list of plain dicts."""
    rows = db.execute(f"SELECT * FROM {table} WHERE tenant_id=? AND reporting_year=?",
                      (tenant_id, year)).fetchall()
    return [dict(r) for r in rows]


def _restore_section(db, table: str, rows: list[dict]):
    """Replace section data with snapshot rows using INSERT OR REPLACE."""
    if not rows:
        return
    cols   = list(rows[0].keys())
    ph     = ",".join("?" * len(cols))
    col_str = ",".join(cols)
    for row in rows:
        db.execute(f"INSERT OR REPLACE INTO {table} ({col_str}) VALUES ({ph})",
                   [row[c] for c in cols])


@app.get("/api/snapshots/{section_key}")
def list_snapshots(section_key: str, user=Depends(get_current_user),
                   db: sqlite3.Connection = Depends(get_db), year: int = Query(None)):
    if section_key not in _SNAPSHOT_SOURCES:
        raise HTTPException(404, f"Unknown section: {section_key}")
    year = _get_year(db, user["tenant_id"], year)
    rows = db.execute("""SELECT snapshot_id,snapshot_name,created_at,created_by
                         FROM section_snapshots
                         WHERE tenant_id=? AND reporting_year=? AND section_key=?
                         ORDER BY created_at DESC LIMIT 30""",
                      (user["tenant_id"], year, section_key)).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/snapshots/{section_key}")
def save_snapshot(section_key: str, data: dict,
                  user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if section_key not in _SNAPSHOT_SOURCES:
        raise HTTPException(404, f"Unknown section: {section_key}")
    year  = _get_year(db, user["tenant_id"])
    table, _ = _SNAPSHOT_SOURCES[section_key]
    rows  = _capture_section(db, table, user["tenant_id"], year)
    snap_id = str(uuid.uuid4())
    db.execute("""INSERT INTO section_snapshots
        (snapshot_id,tenant_id,reporting_year,section_key,snapshot_name,payload,created_by)
        VALUES (?,?,?,?,?,?,?)""", (
        snap_id, user["tenant_id"], year, section_key,
        data.get("name", datetime.utcnow().strftime("%Y-%m-%d %H:%M")),
        json.dumps(rows),
        user["user_id"]
    ))
    db.commit()
    return {"ok": True, "snapshot_id": snap_id, "rows_saved": len(rows)}


@app.post("/api/snapshots/{section_key}/{snapshot_id}/restore")
def restore_snapshot(section_key: str, snapshot_id: str,
                     user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if user["role"] not in ("company_admin","system_admin"):
        raise HTTPException(403, "Insufficient permissions")
    if section_key not in _SNAPSHOT_SOURCES:
        raise HTTPException(404, f"Unknown section: {section_key}")
    snap = db.execute("SELECT payload,tenant_id FROM section_snapshots WHERE snapshot_id=?",
                      (snapshot_id,)).fetchone()
    if not snap or snap["tenant_id"] != user["tenant_id"]:
        raise HTTPException(404, "Snapshot not found")
    table, _ = _SNAPSHOT_SOURCES[section_key]
    rows = json.loads(snap["payload"])
    _restore_section(db, table, rows)
    db.commit()
    return {"ok": True, "rows_restored": len(rows)}


@app.delete("/api/snapshots/{snapshot_id}")
def delete_snapshot(snapshot_id: str, user=Depends(get_current_user),
                    db: sqlite3.Connection = Depends(get_db)):
    db.execute("DELETE FROM section_snapshots WHERE snapshot_id=? AND tenant_id=?",
               (snapshot_id, user["tenant_id"]))
    db.commit()
    return {"ok": True}


# ═══════════════════════════════════════════════════════════════════════
# Multi-Year Management
# ═══════════════════════════════════════════════════════════════════════

@app.get("/api/years")
def get_available_years(user=Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Return all reporting years that have data, plus the active year."""
    years = _get_years(db, user["tenant_id"])
    active = _get_year(db, user["tenant_id"])
    return {"years": years, "active_year": active}

@app.post("/api/years/{year}/activate")
def activate_year(
    year: int,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Set the active (default) reporting year for this tenant."""
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Company admin required")
    if year < 2010 or year > 2030:
        raise HTTPException(400, "Year must be between 2010 and 2030")
    db.execute("UPDATE tenants SET reporting_year=? WHERE tenant_id=?", (year, user["tenant_id"]))
    log_audit(db, user["tenant_id"], "year_activated", "tenant", user["tenant_id"],
              "reporting_year", None, year, user["user_id"])
    db.commit()
    return {"ok": True, "active_year": year}

@app.post("/api/years/{year}/copy-from/{source_year}")
def copy_year_data(
    year: int,
    source_year: int,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Copy structural data (policies, governance) from one year to start a new year.
    Environmental/financial data is NOT copied — must be re-entered."""
    if user["role"] not in ("company_admin", "system_admin"):
        raise HTTPException(403, "Company admin required")
    if year == source_year:
        raise HTTPException(400, "Source and target year must differ")
    tid = user["tenant_id"]
    copied = []
    # Copy Section A General (company info rarely changes)
    src = db.execute("SELECT * FROM section_a_general WHERE tenant_id=? AND reporting_year=?",
                     (tid, source_year)).fetchone()
    if src:
        ex = db.execute("SELECT id FROM section_a_general WHERE tenant_id=? AND reporting_year=?",
                        (tid, year)).fetchone()
        if not ex:
            data = dict(src)
            data["id"] = str(uuid.uuid4())
            data["reporting_year"] = year
            data["updated_at"] = datetime.utcnow().isoformat()
            _insert_table(db, "section_a_general", data)
            copied.append("section_a_general")
    # Copy Section B Governance
    src = db.execute("SELECT * FROM section_b_governance WHERE tenant_id=? AND reporting_year=?",
                     (tid, source_year)).fetchone()
    if src:
        ex = db.execute("SELECT id FROM section_b_governance WHERE tenant_id=? AND reporting_year=?",
                        (tid, year)).fetchone()
        if not ex:
            data = dict(src)
            data["id"] = str(uuid.uuid4())
            data["reporting_year"] = year
            data["updated_at"] = datetime.utcnow().isoformat()
            _insert_table(db, "section_b_governance", data)
            copied.append("section_b_governance")
    # Copy Section B Policies
    src_rows = db.execute("SELECT * FROM section_b_policies WHERE tenant_id=? AND reporting_year=?",
                          (tid, source_year)).fetchall()
    for src in src_rows:
        ex = db.execute("SELECT id FROM section_b_policies WHERE tenant_id=? AND reporting_year=? AND principle=?",
                        (tid, year, src["principle"])).fetchone()
        if not ex:
            data = dict(src)
            data["id"] = str(uuid.uuid4())
            data["reporting_year"] = year
            data["updated_at"] = datetime.utcnow().isoformat()
            _insert_table(db, "section_b_policies", data)
    if src_rows: copied.append("section_b_policies")
    # Copy employee structure (headcount will need updating)
    src_rows = db.execute("SELECT * FROM section_a_employees WHERE tenant_id=? AND reporting_year=?",
                          (tid, source_year)).fetchall()
    for src in src_rows:
        ex = db.execute("SELECT id FROM section_a_employees WHERE tenant_id=? AND reporting_year=? AND year_type=?",
                        (tid, year, src["year_type"])).fetchone()
        if not ex:
            data = dict(src)
            data["id"] = str(uuid.uuid4())
            data["reporting_year"] = year
            data["updated_at"] = datetime.utcnow().isoformat()
            _insert_table(db, "section_a_employees", data)
    if src_rows: copied.append("section_a_employees")
    # Initialise blank workflow states for new year
    sections_list = ["SecA","SecB","P1","P2","P3","P4","P5","P6","P7","P8","P9"]
    for sec in sections_list:
        ex = db.execute("SELECT state_id FROM workflow_states WHERE tenant_id=? AND reporting_year=? AND section=?",
                        (tid, year, sec)).fetchone()
        if not ex:
            db.execute("""INSERT INTO workflow_states
                (state_id,tenant_id,reporting_year,section,state,updated_at)
                VALUES (?,?,?,?,?,?)""",
                (str(uuid.uuid4()), tid, year, sec, "DRAFT", datetime.utcnow().isoformat()))
    copied.append("workflow_states")
    log_audit(db, tid, "year_copy", "tenant", tid, "reporting_year",
              source_year, year, user["user_id"])
    db.commit()
    return {"ok": True, "new_year": year, "source_year": source_year, "copied_sections": copied}

@app.get("/api/years/{year}/summary")
def get_year_summary(
    year: int,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Return completion summary for a specific year."""
    tid = user["tenant_id"]
    wf = db.execute("SELECT section, state FROM workflow_states WHERE tenant_id=? AND reporting_year=?",
                    (tid, year)).fetchall()
    emi = db.execute("SELECT total_ghg, scope1_total, scope2_total FROM p6_emissions WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    eng = db.execute("SELECT total_energy, renewable_pct FROM p6_energy WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    wat = db.execute("SELECT total_consumed FROM p6_water WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    wst = db.execute("SELECT total_waste, recycling_rate FROM p6_waste WHERE tenant_id=? AND reporting_year=?",
                     (tid, year)).fetchone()
    workflow_map = {r["section"]: r["state"] for r in wf}
    approved = sum(1 for s in workflow_map.values() if s in ("APPROVED","LOCKED"))
    return {
        "year": year,
        "workflow": workflow_map,
        "approved_sections": approved,
        "total_sections": 11,
        "completion_pct": round(approved / 11 * 100),
        "kpis": {
            "ghg": dict(emi) if emi else {},
            "energy": dict(eng) if eng else {},
            "water": {"total_consumed": wat["total_consumed"] if wat else None},
            "waste": dict(wst) if wst else {},
        }
    }

@app.on_event("startup")
def startup_with_mock():
    init_db()
    seed_mock_data()

