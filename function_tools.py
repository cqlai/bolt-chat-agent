import smtplib
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate
from typing import Optional, List, Dict, Any

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import json
import pandas as pd
import psycopg2
from langchain_openai import AzureChatOpenAI
import streamlit as st
import datetime
from premailer import transform
import configuration


def execute_db_query(db_configuration, connection_type, timeout, query, write=False):
    try:
        if write:
            print("This function does not support db write at the moment")
        else:
            # print("Reading data from database")
            df = pd.DataFrame()
            connection = st.connection(db_configuration,
                                       type=connection_type)  # with option not supported at the time of development
            df = connection.query(query, ttl=timeout)
            df.fillna('', inplace=True)
            # df.fillna({col: '' if df[col].dtype == 'object' else '' for col in df.columns}, inplace=True)
            return df
    except Exception as exp:
        print(f"Exception :: {exp}")


def apply_color(row, df):
    """
    Apply color formatting to a DataFrame row based on background label values.

    This function uses a predefined color map [XY] where X is used to apply
    background and  Y is used for text color formatting to each cell in a DataFrame
    row based on the corresponding background label value.

    Args:
        row (pd.Series): The DataFrame row to format.
        df (pd.DataFrame): The DataFrame containing the data and background labels.

    Returns:
        list: A list of CSS styles to apply to each cell in the row.
    """
    color_map = {"0": "background-color: #c9c0bb",
                 "1": "",
                 "00": "background-color: #c9c0bb; color: Red",
                 "01": "background-color: #c9c0bb; color: Green",
                 "02": "background-color: #c9c0bb; color: #cc5500",
                 "10": "color: Red",
                 "11": "color: Green",
                 "12": "color: Orange",
                 "20": "background-color: yellow; color: Red",
                 "21": "background-color: yellow; color: Green",
                 "22": "background-color: yellow; color: Orange",
                 "99": "background-color: #808080"}

    return [color_map.get(f"{df.at[row.name, f'{col}_bglabel']}", '') if f'{col}_bglabel' in df.columns else ''
            for col in df.columns]


def send_mail(send_from, send_to, subject, text, files="", file_named="", server="mail.intel.com", html=False):
    """
    Send an email with optional attachment.

    Args:
        send_from (str): Sender email address.
        send_to (str): Recipient email address (single string).
        subject (str): Email subject.
        text (str): Email body content.
        files (str, optional): Path to file to attach. Defaults to "".
        file_named (str, optional): Filename for the attachment. Defaults to "".
        server (str, optional): SMTP server address. Defaults to "mail.intel.com".
        html (bool, optional): If True, send `text` as HTML content. Defaults to False.
    """
    mail_to = send_to

    msg = MIMEMultipart()
    msg['From'] = send_from
    msg['To'] = send_to
    msg['Date'] = formatdate(localtime=True)
    msg['Subject'] = subject

    # Attach the body with the correct MIME type
    if html:
        msg.attach(MIMEText(text, "html"))
    else:
        msg.attach(MIMEText(text, "plain"))

    # Attach file if provided
    if files:
        with open(files, "rb") as f:
            part = MIMEBase('application', "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="{file_named}"')
        msg.attach(part)

    with smtplib.SMTP(server) as smtp:
        smtp.sendmail(send_from, [mail_to, 'chi.qin.lai@intel.com'], msg.as_string())


def current_intel_ww():
    """
    Get the current Intel work week (WW).

    The Intel work week is a combination of the current year and the ISO week number.
    For example, if the current year is 2024 and the ISO week number is 6, the Intel work week will be 202406.

    Returns:
        int: The current Intel work week in the format YYYYWW.
    """
    dt = datetime.datetime.now()
    year, week, day = dt.isocalendar()
    ww = int(f"{year}{week:02d}")
    # print(ww)
    return ww


def previous_intel_ww(no_of_weeks=1):
    """
    Get the previous Intel work week (WW).

    The Intel work week is a combination of the year and the ISO week number.
    For example, if the current year is 2024 and the ISO week number is 6, the Intel work week will be 202406.

    This function calculates the Intel work week for a given number of weeks before the current week.

    Args:
        no_of_weeks (int): The number of weeks to go back from the current week. Default is 1.

    Returns:
        int: The previous Intel work week in the format YYYYWW.
    """
    cdt = datetime.datetime.now()
    dt = cdt - datetime.timedelta(weeks=no_of_weeks)
    year, week, day = dt.isocalendar()
    ww = int(f"{year}{week:02d}")
    # print(ww)
    return ww


def previous_intel_mm(no_of_months=1) -> int:
    """
    Get the previous Intel work week (WW) based on months.

    The Intel work week is a combination of the year and the ISO week number.
    For example, if the current year is 2024 and the ISO week number is 6, the Intel work week will be 202406.

    This function calculates the Intel work week for a given number of months before the current week.

    Args:
        no_of_months (int): The number of months to go back from the current month. Default is 1.

    Returns:
        int: The previous Intel work week in the format YYYYWW.
    """
    cdt = datetime.datetime.now()
    dt = (cdt.replace(day=1) - datetime.timedelta(days=1)).replace(day=1) - datetime.timedelta(days=1)
    for _ in range(no_of_months - 1):
        dt = (dt.replace(day=1) - datetime.timedelta(days=1)).replace(day=1) - datetime.timedelta(days=1)
    year, week, day = dt.isocalendar()
    ww = int(f"{year}{week:02d}")
    return ww


# Declaring Open Ai key and End point
def get_db_connection():
    return psycopg2.connect(
        user=st.secrets["user"],
        password=st.secrets["password"],
        host=st.secrets["host"],
        port=st.secrets["port"],
        database=st.secrets["database"]
    )


def extract_section_from_summary(text: str, section: str) -> str:
    """
    Simulates extracting a section like 'Execution Status' from raw summary text.
    You can later replace this with LLM if needed.
    """
    import re

    # Normalize section titles
    patterns = {
        "Executive Summary": r"(Executive Summary[:\-]?\s*)(.*?)(?=\n[A-Z]|$)",
        "Execution Status": r"(Execution Status[:\-]?\s*)(.*?)(?=\n[A-Z]|$)",
        "Key Challenges and Mitigation Plan": r"(Key Challenges.*?:\s*)(.*?)(?=\n[A-Z]|$)",
        "Next Step and Help Needed": r"(Next Step.*?:\s*)(.*?)(?=\n[A-Z]|$)",
    }

    pattern = patterns.get(section)
    if not pattern:
        return "❗ Unknown section requested."

    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(2).strip()

    return f"⚠️ No {section} found in summary."


# Declaring Open Ai key and End point
llm = AzureChatOpenAI(
    azure_deployment="gpt-4o",
    api_key=st.secrets["azure_openai_api_key"],
    api_version=st.secrets["azure_api_version"],
    azure_endpoint=st.secrets["azure_endpoint"],
)


# Declaring all the tools
@tool
def get_product_PHI_info(ww: str = None, product: str = None, range_of_weeks: int = 0, range_of_months: int = 0) -> any:
    """
    Get the PHI information in a given lot ww and product. The tool owner is Lai, Chi Qin.

    Args:
        ww (str): Full work week format e.g. "202401". If not provided, defaults to the current work week.
        product (str): Product name, e.g., "GRR, SNR, GNRD-HCC".
        range_of_weeks (int): The number of weeks to include in the range, if specified. Default is 0 (only the specified week).
        range_of_months (int): The number of months to include in the range, if specified. Default is 0 (only the specified week).

    Returns:
        Any: JSON string containing the operation reference information if found, otherwise a message indicating no data was found.
    """
    if ww is None:
        ww = str(current_intel_ww())

    connection = get_db_connection()  # Get a new connection

    if range_of_weeks > 0:
        start_ww = int(ww)
        end_ww = int(previous_intel_ww(range_of_weeks))
        sql = f"SELECT * FROM post_silicon_flat WHERE product = '{product}' AND ww BETWEEN '{end_ww}' AND '{start_ww}'"
    elif range_of_months > 0:
        start_ww = int(ww)
        end_ww = int(previous_intel_mm(range_of_months))
        sql = f"SELECT * FROM post_silicon_flat WHERE product = '{product}' AND ww BETWEEN '{end_ww}' AND '{start_ww}'"
    else:
        sql = f"SELECT * FROM post_silicon_flat WHERE product = '{product}' AND ww = '{ww}'"

    df = pd.read_sql_query(sql, connection)
    connection.close()  # Close the connection after use

    if df.empty:
        return "No Data Found"

    df = df.astype(str)
    result = []
    for index, row in df.iterrows():
        result.append({
            "product": row['product'],
            "Work week": row['ww'],
            "S@": row['stuckat'] + "(" + row['stuckat_phi'] + ")",
            "@S": row['atstuck'] + "(" + row['atstuck_phi'] + ")",
            "Shipped RISO": row['shipped_riso'] + "(" + row['shipped_riso_phi'] + ")",
            "RISO": row['riso'] + "(" + row['riso_phi'] + ")",
            "SDT yield": row['sdt_yield'] + "(" + row['sdt_yield_phi'] + ")",
            "Die yield sellable": row['die_yield_sellable'] + "(" + row['die_yield_sellable_phi'] + ")",
            "Backend yield": row['backend_yield'] + "(" + row['backend_yield_phi'] + ")",
            "Total yield fully featured": row['total_yield_fully_featured'] + "(" +
                                          row['total_yield_fully_featured_phi'] + ")",
            "Total yield sellable": row['total_yield_sellable'] + "(" + row['total_yield_sellable_phi'] + ")",
            "DPM": row['dpm'] + "(" + row['dpm_phi'] + ")",
            "DPM customer LRR": row['dpm_lrr'] + "(" + row['dpm_lrr_phi'] + ")",
            "PPVm": row['ppvm'] + "(" + row['ppvm_phi'] + ")",
            "PPVs": row['ppvs'] + "(" + row['ppvs_phi'] + ")",
            "Burn in": row['burn_in'] + "(" + row['burn_in_phi'] + ")",
            "Total test time": row['total_test_time'] + "(" + row['total_test_time_phi'] + ")",
        })

    return json.dumps(result)


@tool
def get_product_field_info(ww: str, product: str, field: str) -> any:
    """
    Get the field infomation in a given ww and product. The tool owner is Lai, Chi Qin.

    Args:
        ww (str): Full work week format e.g. "202401".
        product (str): Product name, e.g., "GRR, SNR, GNRD-HCC".
        field (str): Field name, e.g.,

    Returns:
        Any: JSON string containing the operation reference information if found, otherwise a message indicating no data was found.
    """
    connection = get_db_connection()  # Get a new connection
    sql = "SELECT * FROM post_silicon_flat WHERE (product = '" + product + "' AND ww = '" + ww + "')"
    df = pd.read_sql_query(sql, connection)
    connection.close()  # Close the connection after use

    if df.empty:
        return "No Data Found"
    df = df.astype(str)

    if field == "stuckat" or "S@":
        field_value = df['stuckat'].iloc[0] + "(" + df['stuckat_phi'].iloc[0] + ")"
    elif field == "atstuck" or "@s":
        field_value = df['atstuck'].iloc[0] + "(" + df['atstuck_phi'].iloc[0] + ")"
    elif field == "Shipped RISO":
        field_value = df['shipped_riso'].iloc[0] + "(" + df['shipped_riso_phi'].iloc[0] + ")"
    elif field == "RISO":
        field_value = df['riso'].iloc[0] + "(" + df['riso_phi'].iloc[0] + ")"
    elif field == "SDT yield":
        field_value = df['sdt_yield'].iloc[0] + "(" + df['sdt_yield_phi'].iloc[0] + ")"
    elif field == "Die yield sellable":
        field_value = df['die_yield_sellable'].iloc[0] + "(" + df['die_yield_sellable_phi'].iloc[0] + ")"
    elif field == "Backend yield":
        field_value = df['backend_yield'].iloc[0] + "(" + df['backend_yield_phi'].iloc[0] + ")"
    elif field == "Total yield fully featured":
        field_value = df['total_yield_fully_featured'].iloc[0] + "(" + df['total_yield_fully_featured_phi'].iloc[
            0] + ")"
    elif field == "Total yield sellable":
        field_value = df['total_yield_sellable'].iloc[0] + "(" + df['total_yield_sellable_phi'].iloc[0] + ")"
    elif field == "DPM":
        field_value = df['dpm'].iloc[0] + "(" + df['dpm_phi'].iloc[0] + ")"
    elif field == "DPM customer LRR":
        field_value = df['dpm_lrr'].iloc[0] + "(" + df['dpm_lrr_phi'].iloc[0] + ")"
    elif field == "PPVm":
        field_value = df['ppvm'].iloc[0] + "(" + df['ppvm_phi'].iloc[0] + ")"
    elif field == "PPVs":
        field_value = df['ppvs'].iloc[0] + "(" + df['ppvs_phi'].iloc[0] + ")"
    elif field == "Burn in":
        field_value = df['burn_in'].iloc[0] + "(" + df['burn_in_phi'].iloc[0] + ")"
    elif field == "Total test time":
        field_value = df['total_test_time'].iloc[0] + "(" + df['total_test_time_phi'].iloc[0] + ")"

    return json.dumps(
        {
            "product": df['product'].iloc[0],
            "Work week": df['ww'].iloc[0],
            field: field_value
        })


@tool
def get_product_yield_info(ww: str, product: str) -> any:
    """
    Get the yield infomation including Shipped RISO,RISO,SDT yield,Die yield sellable,Backend yield,Total yield fully
    featured,Total yield sellable  only in a given lot ww and product. The tool owner is Lai, Chi Qin.

    Args:
        ww (str): Full work week format e.g. "202401".
        product (str): Product name, e.g., "GRR, SNR, GNRD-HCC".

    Returns:
        Any: JSON string containing the operation reference information if found, otherwise a message indicating no data was found.
    """
    connection = get_db_connection()  # Get a new connection
    sql = "SELECT * FROM post_silicon_flat WHERE (product = '" + product + "' AND ww = '" + ww + "')"
    df = pd.read_sql_query(sql, connection)
    connection.close()  # Close the connection after use

    if df.empty:
        return "No Data Found"
    df = df.astype(str)
    return json.dumps(
        {
            "product": df['product'].iloc[0],
            "Work week": df['ww'].iloc[0],
            "Shipped RISO": df['shipped_riso'].iloc[0] + "(" + df['shipped_riso_phi'].iloc[0] + ")",
            "RISO": df['riso'].iloc[0] + "(" + df['riso_phi'].iloc[0] + ")",
            "SDT yield": df['sdt_yield'].iloc[0] + "(" + df['sdt_yield_phi'].iloc[0] + ")",
            "Die yield sellable": df['die_yield_sellable'].iloc[0] + "(" + df['die_yield_sellable_phi'].iloc[0] + ")",
            "Backend yield": df['backend_yield'].iloc[0] + "(" + df['backend_yield_phi'].iloc[0] + ")",
            "Total yield fully featured": df['total_yield_fully_featured'].iloc[0] + "(" +
                                          df['total_yield_fully_featured_phi'].iloc[0] + ")",
            "Total yield sellable": df['total_yield_sellable'].iloc[0] + "(" + df['total_yield_sellable_phi'].iloc[
                0] + ")",
        })


# @tool
# def get_product_update(ww: str, product: str) -> any:
#    """
#    Get the ops review update only in a given lot ww and product. The tool owner is Lai, Chi Qin.
#
#    Args:
#        ww (str): Full work week format e.g. "202401".
#        product (str): Product name, e.g., "GRR, SNR, GNRD-HCC".
#
#    Returns:
#        Any: JSON string containing the operation reference information if found, otherwise a message indicating no data was found.
#    """
#    connection = get_db_connection()  # Get a new connection
#    sql = "SELECT * FROM phi_reviewsummary WHERE (_product LIKE '" + product + "' AND _work_week = '" + ww + "')"
#    df = pd.read_sql_query(sql, connection)
#    connection.close()  # Close the connection after use
#
#    if df.empty:
#        return "No Data Found"
#    df = df.astype(str)
#    return json.dumps(
#        {
#            "Work Week": df['_product'].iloc[0],
#            "product": df['_work_week'].iloc[0],
#            "key summary": df['_summary'].iloc[0],
#        })

@tool
def get_executive_summary_table(
        ww: Optional[str] = None,
        send_email_flag: bool = False,
        recipient_email: Optional[str] = None,
        product: Optional[str] = None,
        product_table_query: str = "WW == @ww",
        product_table_header: str = "Executive Summary Table",
        product_table_phi_header: str = "Execution Dashboard"
) -> Any:
    """
    Get executive summary table for a given work week (ww) from weekly_product_summary table and optionally send email.
    Uses LLM to generate a nicely formatted HTML table with columns 'Product' and 'Executive Summary'.
    """
    if not ww:
        return json.dumps({"reports": [], "email_status": "Work week (ww) parameter is required."})

    connection = get_db_connection()

    # Query the executive summary for the specified WW
    sql = f"""
        SELECT product, executive_summary
        FROM weekly_product_summary
        WHERE ww = '{ww}'
        ORDER BY product;
    """
    print(sql)

    df = pd.read_sql_query(sql, connection)
    connection.close()

    if df.empty:
        return json.dumps({"reports": [], "email_status": f"No data found for WW {ww}."})

    # Rename columns for consistency
    df.rename(columns={"product": "Product", "executive_summary": "Executive Summary"}, inplace=True)

    # Prepare input prompt for LLM to generate HTML table

    table_text = df.to_string(index=False)
    messages = [
        HumanMessage(content=(
            f"Generate only a clean, professional HTML table with columns 'Product' and 'Executive Summary' "
            f"using the following data for WW {ww}:\n\n{table_text}\n\n"
            f"The HTML should include table headers and appropriate table tags."
            f"Fit the 'Product' column to fit the product names"
            f"'Executive Summary' column can be max width"
        ))
    ]

    html_table = ""
    try:
        response = llm(messages)  # Call the LLM with prompt

        # Extract HTML table from response
        if hasattr(response, "content"):
            raw_html = response.content.strip()
        elif isinstance(response, dict) and "choices" in response:
            raw_html = response["choices"][0]["message"]["content"].strip()
        elif isinstance(response, dict) and "text" in response:
            raw_html = response["text"].strip()
        else:
            raw_html = str(response).strip()

        # Clean and prepend title
        clean_html = raw_html.strip("`").replace("```html", "").replace("```", "").replace("html", "").replace("html", "").strip()
        title_html = f"<h1 style='color:#0070C0; font-size:26px;'>MPE Execution Summary WW{ww} </h1>"
        html_table = title_html + clean_html

    except Exception as e:
        html_table = f"<p>(Failed to generate HTML table: {e})</p>"
    product_table_html = ""
    df_product_data = execute_db_query(**configuration.boltz_connect, write=False, query=configuration.phi_data)
    print(df_product_data)
    if df_product_data is not None and ww is not None:
        df_product_df = pd.DataFrame(df_product_data)

        product_t = product[1:] if product and "All" in product else product

        filtered_columns = [col for col in df_product_df.columns if
                            any(sub in col for sub in ['_bglabel', '_raw', '_comment', 'WW', 'rn'])]

        df_t = df_product_df.query(product_table_query)
        df_t = df_t.replace({r'\(\)': "", r'^\((.*)\)$': ""}, regex=True)
        if product and product != "All":
            df_t = df_t.query("WW == @ww and Product in @product_t")
        else:
            df_t = df_t.query("WW == @ww")

        styler = df_t.style.apply(lambda row: apply_color(row, df_t), axis=1)
        styler = styler.hide(axis="index").hide(subset=filtered_columns, axis="columns")

        html_with_css = styler.to_html(escape=False)

        # Add CSS for borders and padding
        style_block = """
        <style>
          table {
            border-collapse: collapse;
            border: 1px solid black;
          }
          th, td {
            border: 1px solid black;
            padding: 4px 8px;
          }
        </style>
        """

        html_with_css = style_block + html_with_css

        product_table_html = transform(html_with_css)

        url = "https://boltz.intel.com/phi"
        email_body_html = (
            f"<h2>{product_table_phi_header} "
            f'<a href="{url}" target="_blank" style="font-weight: normal; font-size: smaller; margin-left: 8px;">(CLICK ME!)</a>'
            f"</h2>{product_table_html}"
        )
    email_status = None
    if send_email_flag:
        if recipient_email:
            sys_mail_id = "sys_boltz@intel.com"
            smtp_server = "mail.intel.com"
            subject = f"[BOLTZ] Executive Summary Report WW{ww}"
            url = "https://boltz.intel.com/phi"
            email_body_html = (
                f"<h2>{html_table}"
                f"<h2>{product_table_phi_header}"
                f'<a href="{url}" target="_blank" style="font-weight: normal; font-size: smaller; margin-left: '
                f'8px;">(CLICK ME!)</a>'
                f"</h2>{product_table_html}"
            )
            try:
                send_mail(sys_mail_id, recipient_email, subject,email_body_html, "", "", smtp_server,
                          html=True)
                email_status = f"Email sent successfully to {recipient_email}."
            except Exception as e:
                email_status = f"Failed to send email: {e}"
        else:
            email_status = "Recipient email not provided, email not sent."

    return json.dumps({"html_table": html_table, "email_status": email_status})


@tool
def get_status_comments(
        ww: Optional[str] = None,
        product: Optional[str] = None,
        send_email_flag: bool = False,
        recipient_email: Optional[str] = None,
        df_product: Optional[List[Dict[str, Any]]] = None,
        product_table_header: str = "Execution Dashboard",
        product_table_query: str = "WW == @ww",
        full_view: bool = True
) -> Any:
    """
    Get all status comments for a given work week (ww) and product.
    """
    connection = get_db_connection()

    conditions = []
    if ww:
        conditions.append(f"ww = '{ww}'")
    if product:
        conditions.append(f"product ILIKE '%{product}%'")

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"""
        SELECT ww, product, status_comment
        FROM post_silicon_flat
        {where_clause}
        ORDER BY ww, product;
    """
    print(sql)

    df = pd.read_sql_query(sql, connection)
    connection.close()

    if df.empty:
        return json.dumps({"reports": [], "message": "No Data Found"})

    grouped = df.groupby('ww')

    reports = []

    for workweek, group in grouped:
        year = workweek[:4]

        report_lines = [
            f"NXNE MPE - Weekly Status Report (WW {workweek}'{year})\nIntel Confidential\nExecutive Update\n"
        ]

        for _, row in group.iterrows():
            report_lines.append(f"- [{row['product']}]")
            status_comment = row['status_comment'] if row['status_comment'] else ""
            comment_lines = status_comment.strip().splitlines()
            for line in comment_lines:
                report_lines.append(f"  - {line}")
            report_lines.append("")

        report_text = "\n".join(report_lines).strip()
        reports.append(report_text)

    product_table_html = ""
    df_product_data = execute_db_query(**configuration.boltz_connect, write=False, query=configuration.phi_data)
    print(df_product_data)
    if df_product_data is not None and ww is not None:
        df_product_df = pd.DataFrame(df_product_data)

        product_t = product[1:] if product and "All" in product else product

        filtered_columns = [col for col in df_product_df.columns if
                            any(sub in col for sub in ['_bglabel', '_raw', '_comment', 'WW', 'rn'])]

        df_t = df_product_df.query(product_table_query)
        df_t = df_t.replace({r'\(\)': "", r'^\((.*)\)$': ""}, regex=True)
        if product and product != "All":
            df_t = df_t.query("WW == @ww and Product in @product_t")
        else:
            df_t = df_t.query("WW == @ww")

        styler = df_t.style.apply(lambda row: apply_color(row, df_t), axis=1)
        styler = styler.hide(axis="index").hide(subset=filtered_columns, axis="columns")

        html_with_css = styler.to_html(escape=False)

        # Add CSS for borders and padding
        style_block = """
        <style>
          table {
            border-collapse: collapse;
            border: 1px solid black;
          }
          th, td {
            border: 1px solid black;
            padding: 4px 8px;
          }
        </style>
        """

        html_with_css = style_block + html_with_css

        product_table_html = transform(html_with_css)

    reports_html = "<br><br>---<br><br>".join([r.replace("\n", "<br>") for r in reports])

    if product_table_html:
        url = "https://boltz.intel.com/phi"
        email_body_html = (
            f"{reports_html}<br><br>---<br><br>"
            f"<h2>{product_table_header} "
            f'<a href="{url}" target="_blank" style="font-weight: normal; font-size: smaller; margin-left: 8px;">(CLICK ME!)</a>'
            f"</h2>{product_table_html}"
        )
    else:
        email_body_html = reports_html

    email_status = None

    if send_email_flag:
        if recipient_email:
            sys_mail_id = "sys_boltz@intel.com"
            smtp_server = "mail.intel.com"
            subject = "[BOLTZ] AI report"
            try:
                send_mail(sys_mail_id, recipient_email, subject, email_body_html, "", "", smtp_server, html=True)
                email_status = f"Email sent successfully to {recipient_email}."
            except Exception as e:
                email_status = f"Failed to send email: {e}"
        else:
            email_status = "Recipient email not provided, email not sent."

    return json.dumps({"reports": reports, "email_status": email_status})


@tool
def get_summary_section(
        ww: Optional[str] = None,
        product: Optional[str] = None,
) -> str:
    """
    Retrieve executive summary, executive status, Key Challenges and Mitigation Plan, and next steps for a given WW and product.
    If 'product' is 'all', '*', 'any', or None, retrieve all products for the given WW.
    """
    connection = get_db_connection()

    # Normalize product input
    product = product.strip().lower() if product else None
    ignore_product_filter = product in (None, '', 'all', '*', 'any')

    conditions = []
    if ww:
        conditions.append(f"ww LIKE '%{ww}%'")
    if not ignore_product_filter:
        conditions.append(f"product ILIKE '%{product}%'")

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    sql = f"""
        SELECT ww, product, summary
        FROM biweekly_opsreview
        {where_clause}
        ORDER BY ww, product;
    """
    print(sql)
    df = pd.read_sql_query(sql, connection)
    connection.close()

    if df.empty:
        return f"No data found for WW: {ww} and Product: {product or 'all'}"

    response_blocks = []

    for _, row in df.iterrows():
        response_blocks.append(
            f"📦 <b>{row['product']}</b> (WW {row['ww']}):<br>{row['summary']}<br><hr>"
        )

    return "\n".join(response_blocks)


tools = [get_product_PHI_info, get_product_field_info, get_status_comments, get_summary_section,
         get_executive_summary_table]

# Create a chatbot with tool binding using LangChain
llm_with_tools = llm.bind_tools(tools)

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a helpful assistent"),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ]
)

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
