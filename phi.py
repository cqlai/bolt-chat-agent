import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import configuration
from generic import *
import sqlalchemy

from login_UI import login_ui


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


def generate_product_table(df, header, ww, product, query, full_view=True):
    """
     Generate and display a product table based on the given parameters.

     This function filters and formats a DataFrame based on the provided work week (WW),
     product, and query conditions. It then displays the resulting table using Streamlit.

     Args:
         df (pd.DataFrame): The DataFrame containing product data.
         header (str): The header to display above the table.
         ww (str): The work week to filter the data.
         product (str): The product to filter the data. If "All", all products are included.
         query (str): The query string to filter the DataFrame.

     Returns:
         None
     """
    product_t = product[1:] if "All" in product else product
    st.subheader(header)
    filtered_columns = [col for col in df.columns if
                        any(sub in col for sub in ['_bglabel', '_raw', '_comment', 'WW', 'rn'])]
    # df_t = df.drop(df.filter(regex='_bglabel|_raw').columns, axis=1)
    df_t = df.query(query)
    df_t = df_t.replace({r'\(\)': "", r'^\((.*)\)$': ""}, regex=True)
    if product != "All":
        df_t = df_t.query("WW == @ww and Product in @product_t")
    else:
        df_t = df_t.query("WW == @ww")

    styler = df_t.style.apply(lambda row: apply_color(row, df_t), axis=1)
    styler = styler.hide(axis="index").hide(subset=filtered_columns, axis="columns")

    # do not directly assign the full view to expanded mode option in st.expander as the actual gui doesnt fit in the
    # expander in all usage cases
    if full_view:
        st.write(styler.to_html(escape=False), unsafe_allow_html=True)
    else:
        with st.expander("Table", expanded=False):
            st.write(styler.to_html(escape=False), unsafe_allow_html=True)


# def generate_product_owner_table(df, header, ww, product, query, full_view=True):
#     """
#      Generate and display a product owner table based on the given parameters.
#
#      This function filters and formats a DataFrame based on the provided work week (ww),
#      product, and query conditions. It then displays the resulting table using Streamlit.
#
#      Args:
#          df (pd.DataFrame): The DataFrame containing product data.
#          header (str): The header to display above the table.
#          ww (str): The work week to filter the data.
#          product (str): The product to filter the data. If "All", all products are included.
#          query (str): The query string to filter the DataFrame.
#
#      Returns:
#          None
#      """
#     product_t = product[1:] if "All" in product else product
#     st.subheader(header)
#     filtered_columns = [col for col in df.columns if
#                         any(sub in col for sub in ['_bglabel', '_raw', '_comment', 'WW', 'rn'])]
#     # df_t = df.drop(df.filter(regex='_bglabel|_raw').columns, axis=1)
#     df_t = df.query(query)
#     df_t = df_t.replace({r'\(\)': "", r'^\((.*)\)$': ""}, regex=True)
#     if product != "All":
#         df_t = df_t.query("WW == @ww and Product in @product_t")
#     else:
#         df_t = df_t.query("WW == @ww")
#
#     styler = df_t.style.apply(lambda row: apply_color(row, df_t), axis=1)
#     styler = styler.hide(axis="index").hide(subset=filtered_columns, axis="columns")
#
#     # do not directly assign the full view to expanded mode option in st.expander as the actual gui doesnt fit in the
#     # expander in all usage cases
#     if full_view:
#         st.write(styler.to_html(escape=False), unsafe_allow_html=True)
#     else:
#         with st.expander("Product Table", expanded=False):
#             st.write(styler.to_html(escape=False), unsafe_allow_html=True)


def generate_comments(df, ww, product, product_list):
    """
    Generate and display comments for the given products and work week.

    This function retrieves comments from the database for the specified work week (WW) and products.
    It then formats and displays these comments using Streamlit.

    Args:
        connection (dict): The database connection parameters.
        ww (str): The work week to filter the comments.
        product (str): The product to filter the comments. If "All", comments for all products are retrieved.
        product_list (list): The list of products to filter the comments.

    Returns:
        None
    """

    product_list_t = product_list[1:] if product == "All" else [product]
    df_comments = df.query("WW == @ww and Product in @product_list_t")
    filtered_columns = [col for col in df_comments.columns if
                        not any(sub in col for sub in ['Product', '_comment'])]
    df_comments = df_comments.drop(df_comments.filter(filtered_columns).columns, axis=1)

    comments = ""
    for index, row in df_comments.iterrows():
        text = ""
        for key, value in row.items():
            if str(value).strip() and key not in ["id", "Product", "WW"]:
                text += f"\t{value}\n"
        if text.strip():
            comments += row["Product"] + " :\n" + text + "\n\n"
    st.text_area(label="Executive Summary", value=comments)


def generate_product_graph(df, product):
    """
        Generate and display product graphs based on the given DataFrame and product.

        This function creates and displays multiple graphs using Plotly and Streamlit.
        It filters the DataFrame based on the provided product and generates scatter plots
        for different categories.

        Args:
            df (pd.DataFrame): The DataFrame containing product data.
            product (str): The product to filter the data. If "All", graphs for all products are generated.

        Returns:
            None
        """
    product_t = product[1:] if "All" in product else product
    g1, g2 = st.columns(2)
    g3, g4 = st.columns(2)
    raw_columns = [col for col in df.columns if any(sub in col for sub in ['_raw'])]
    df[raw_columns] = df[raw_columns].apply(pd.to_numeric, errors='coerce')
    cat_list = {g1: "Back End Yield_raw", g2: "Total Yield Sellable_raw", g3: "Intel Verified DPM_raw",
                g4: "Total Test Time (sec)_raw"}

    if product != "All":
        df_t = {product: df.query("Product in @product_t and not Status.str.contains('EXIT')")}
    else:
        df_q = df.query("not Status.str.contains('EXIT')")
        unq_prod = df_q["Product"].unique().tolist()
        df_t = {Product: df_q[df_q["Product"] == Product] for Product in unq_prod}

    for gcol, cat in cat_list.items():
        fig = go.Figure(layout={'colorway': px.colors.qualitative.Alphabet})
        with gcol:
            gcol.write(cat.replace("_raw", "").strip())
            for Product, data in df_t.items():
                fig = fig.add_trace(go.Scatter(x=data["WW"], y=data[cat], name=Product))
                fig = fig.add_trace(
                    go.Scatter(x=data["WW"], y=data[cat.replace("_raw", "_phi_raw")], name=Product + "_phi",
                               line=dict(dash='dot')))
            fig.update_xaxes(tickformat="000", type='category', categoryorder='category ascending')
            st.plotly_chart(fig)

    substring_columns = [col.replace("_raw", "") for col in raw_columns]
    categories = st.multiselect("Custom Charts", substring_columns, max_selections=2)

    fig_cat = go.Figure(layout={'colorway': px.colors.qualitative.Alphabet})
    for options in categories:
        for Product, data in df_t.items():
            fig_cat = fig_cat.add_trace(
                go.Scatter(x=data["WW"], y=data[options + "_raw"], name=Product + " " + options))
    fig_cat.update_xaxes(tickformat="000", type='category', categoryorder='category ascending')
    st.plotly_chart(fig_cat)


def main():
    # Optional: Clear streamlit cache only when necessary
    # if hasattr(st.cache_data, 'clear'):
    #     st.cache_data.clear()

    st.set_page_config(
        page_title="Boltz :: PHI",
        page_icon=":bar_chart:",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    # login_sso()  # Uncomment if you have this function

        # --- Check and cache df ---
    if "df_phi" not in st.session_state:
        df = execute_db_query(**configuration.boltz_connect, write=False, query=configuration.phi_data)
        if df is None:
            st.write("Unable to obtain data, please refresh the page to try again.")
            return
        st.session_state.df_phi = df
    else:
        df = st.session_state.df_phi

    # --- Prepare product list string for safe SQL query ---
    products = df["Product"].unique().tolist()
    escaped_products = [product.replace("'", "\\'") for product in products]
    product_list_str = "(" + ",".join(f"'{p}'" for p in escaped_products) + ")"

    # --- Check and cache df_owners ---
    if "df_phi_owners" not in st.session_state:
        owner_query = configuration.owner_data.format(product_list_str)
        df_owners = execute_db_query(**configuration.boltz_connect, write=False, query=owner_query)
        st.session_state.df_phi_owners = df_owners
    else:
        df_owners = st.session_state.df_phi_owners

    report_query_conditions = {
        "Executive Summary": "WW == @ww and not Status.str.contains('EXIT')",
        "Active": "WW == @ww and not Status.str.contains('PRQ|EXIT')",
        "PRQ/PostPRQ": "WW == @ww and Status.str.contains('PRQ') and not Status.str.contains('EXIT')"
    }

    # Layout columns
    col1, col2, col3, col4, col5, _, _, col8 = st.columns([1, 1, 1, 2, 0.5, 0.5, 0.5, 1])

    with col1:
        report_type = st.selectbox(
            label="Report Type",
            label_visibility="visible",
            options=["Executive Summary", "Active", "PRQ/PostPRQ", "Pre Silicon", "Tracker"]
        )

    with col2:
        ww = st.selectbox(label="WW", label_visibility="visible", options=df["WW"].unique().tolist())

    with col3:
        if report_type in report_query_conditions:
            filtered_products = df.query(report_query_conditions[report_type])["Product"].unique().tolist()
        else:
            filtered_products = df["Product"].unique().tolist()

        product = st.selectbox(label="Product", label_visibility="visible", options=["All"] + filtered_products)

    with col4:
        #chatbot_prompt_bar()
        prompt = st.text_input(
            label="",
            placeholder="Ask Boltz Agent...",
            key="chat_prompt_input"
        )
    #with col5:
    #    submitted = st.button("Ask", key="ask_fallback")
    with col8:
        st.page_link(label="Settings", page="pages/phi_settings.py", icon=":material/settings:")
    if prompt:
        st.session_state.init_prompt = prompt
        st.switch_page("pages/phi_chatbot.py")
    query_str = report_query_conditions.get(report_type, None)

    generate_product_table(df, header=report_type, ww=ww, product=product, query=query_str, full_view=True)
    generate_product_table(df_owners, header="Product Data Owners", ww=ww, product=product, query=query_str, full_view=False)

    generate_comments(df, ww=ww, product=product, product_list=filtered_products)
    generate_product_graph(df, product=product)





if __name__ == '__main__':
    main()
