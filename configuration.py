import streamlit as st

boltz_connect = {
    "db_configuration": "boltz_postgresql",
    "connection_type": "sql",
    "timeout": "10m"
}

phi_data = """
        WITH ww_list AS (
            SELECT DISTINCT ww 
            FROM post_silicon_flat 
            ORDER BY ww DESC 
            LIMIT 12
        ) 
        SELECT ww AS "WW",
            product AS "Product",
            process_node AS "Process Node",
            die_size AS "Die Size (mm2)", 
            status AS "Status",
            CONCAT(ROUND(stuckat, 2),'(',stuckat_phi,')') AS "S@",
            CONCAT(ROUND(atstuck, 2),'(',atstuck_phi,')') AS "@S",
            CONCAT(ROUND(riso, 2),'(',riso_phi,')') AS "Riso",
            CONCAT(ROUND(sdt_yield, 2),'(',sdt_yield_phi,')') AS "SDT Yield",
            CONCAT(ROUND(die_yield_sellable, 2),'(',die_yield_sellable_phi,')') AS "Die Yield Sellable",
            CONCAT(ROUND(backend_yield, 2),'(',backend_yield_phi,')') AS "Back End Yield",
            CONCAT(ROUND(total_yield_sellable, 2),'(',total_yield_sellable_phi,')') AS "Total Yield Sellable",
            CONCAT(ROUND(dpm, 2),'(',dpm_phi,')') AS "Intel Verified DPM",
            CONCAT(ROUND(dpm_lrr, 2),'(',dpm_lrr_phi,')') AS "DPM Customer LRR",
            CONCAT(ROUND(ppvm, 2),'(',ppvm_phi,')') AS "PPVM Test Time (min)",
            CONCAT(ROUND(ppvs, 2),'(',ppvs_phi,')') AS "PPVS Test Time (min)",
            CONCAT(ROUND(burn_in, 2),'(',burn_in_phi,')') AS "BIT (sec)",
            CONCAT(ROUND(total_test_time, 2),'(',total_test_time_phi,')') AS "Total Test Time (sec)",
            ROUND(stuckat, 2) AS "S@_raw",
            ROUND(stuckat_phi,2) AS "S@_phi_raw",
            ROUND(atstuck, 2) AS "@S_raw",
            ROUND(atstuck_phi,2) AS "@S_phi_raw",
            ROUND(riso, 2) AS "Riso_raw",
            ROUND(riso_phi,2) AS "Riso_phi_raw",
            ROUND(sdt_yield, 2) AS "SDT Yield_raw",
            ROUND(sdt_yield_phi,2) AS "SDT Yield_phi_raw",
            ROUND(die_yield_sellable, 2) AS "Die Yield Sellable_raw",
            ROUND(die_yield_sellable_phi,2) AS "Die Yield Sellable_phi_raw",
            ROUND(backend_yield, 2) AS "Back End Yield_raw",
            ROUND(backend_yield_phi,2) AS "Back End Yield_phi_raw",
            ROUND(total_yield_sellable, 2) AS "Total Yield Sellable_raw",
            ROUND(total_yield_sellable_phi,2) AS "Total Yield Sellable_phi_raw",
            ROUND(dpm, 2) AS "Intel Verified DPM_raw",
            ROUND(dpm_phi,2) AS "Intel Verified DPM_phi_raw",
            ROUND(dpm_lrr, 2) AS "DPM Customer LRR_raw",
            ROUND(dpm_lrr_phi,2) AS "DPM Customer LRR_phi_raw",
            ROUND(ppvm, 2) AS "PPVM Test Time (min)_raw",
            ROUND(ppvm_phi,2) AS "PPVM Test Time (min)_phi_raw",
            ROUND(ppvs, 2) AS "PPVS Test Time (min)_raw",
            ROUND(ppvs_phi,2) AS "PPVS Test Time (min)_phi_raw",
            ROUND(burn_in, 2) AS "BIT (sec)_raw",
            ROUND(burn_in_phi,2) AS "BIT (sec)_phi_raw",
            ROUND(total_test_time, 2) AS "Total Test Time (sec)_raw",
            ROUND(total_test_time_phi,2) AS "Total Test Time (sec)_phi_raw",
            stuckat_bglabel AS "S@_bglabel",
            atstuck_bglabel AS "@S_bglabel",
            riso_bglabel AS "Riso_bglabel",
            sdt_yield_bglabel AS "SDT Yield_bglabel",
            die_yield_sellable_bglabel AS "Die Yield Sellable_bglabel",
            backend_yield_bglabel AS "Back End Yield_bglabel",
            total_yield_sellable_bglabel AS "Total Yield Sellable_bglabel",
            dpm_bglabel AS "Intel Verified DPM_bglabel",
            dpm_lrr_bglabel AS "DPM Customer LRR_bglabel",
            ppvm_bglabel AS "PPVM Test Time (min)_bglabel",
            ppvs_bglabel AS "PPVS Test Time (min)_bglabel",
            burn_in_bglabel AS "BIT (sec)_bglabel",
            total_test_time_bglabel AS "Total Test Time (sec)_bglabel",
            status_comment AS "Status_comment",
            stuckat_comment AS "S@_comment",
            atstuck_comment AS "@S_comment",
            riso_comment AS "Riso_comment",
            sdt_yield_comment AS "SDT Yield_comment",
            die_yield_sellable_comment AS "Die Yield Sellable_comment",
            backend_yield_comment AS "Back End Yield_comment",
            total_yield_sellable_comment AS "Total Yield Sellable_comment",
            dpm_comment AS "Intel Verified DPM_comment",
            dpm_lrr_comment AS "DPM Customer LRR_comment",
            ppvm_comment AS "PPVM Test Time (min)_comment",
            ppvs_comment AS "PPVS Test Time (min)_comment",
            burn_in_comment AS "BIT (sec)_comment",
            total_test_time_comment AS "Total Test Time (sec)_comment"
        FROM post_silicon_flat 
        WHERE 
            ww in (SELECT ww from ww_list)
            ORDER BY 
            WW DESC,
            Product ASC
    """

update_phi_data = """UPDATE post_silicon_flat
                     SET {}
                     WHERE WW = '{}' AND Product = '{}';"""

owner_data = """
        WITH RankedResults AS (
            SELECT
                ww AS "WW",
                product AS "Product",
                status AS "Status",
                stuckat AS "S@",
                atstuck AS "@S",
                riso AS "Riso",
                sdt_yield AS "SDT Yield",
                die_yield_sellable AS "Die Yield Sellable",
                backend_yield AS "Back End Yield",
                total_yield_sellable AS "Total Yield Sellable",
                dpm AS "Intel Verified DPM",
                dpm_lrr AS "DPM Customer LRR",
                ppv AS "PPV Test Time",
                burn_in AS "BIT",
                total_test_time AS "Total Test Time",
                ROW_NUMBER() OVER (PARTITION BY product ORDER BY id DESC) AS rn 
            FROM
                post_silicon_data_owners
            where product in {}
        )
        SELECT
            "WW",
            "Product",
            "Status",
            "S@",
            "@S",
            "Riso",
            "SDT Yield",
            "Die Yield Sellable",
            "Back End Yield",
            "Total Yield Sellable",
            "Intel Verified DPM",
            "DPM Customer LRR",
            "PPV Test Time",
            "BIT",
            "Total Test Time"
        FROM
            RankedResults
        WHERE
            rn = 1
    """

update_owner_data = """UPDATE post_silicon_data_owners
                       SET {}
                       WHERE WW = '{}' AND Product = '{}';"""

connection_parameters = {
                'dbname': st.secrets.connections.boltz_postgresql.database,
                'user': st.secrets.connections.boltz_postgresql.username,
                'password': st.secrets.connections.boltz_postgresql.password,
                'host': st.secrets.connections.boltz_postgresql.host,
                'port': st.secrets.connections.boltz_postgresql.port
            }