import streamlit as st
import pandas as pd
import psycopg2
import datetime

from function_tools import agent_executor


def chatbot_prompt_bar():
    with st.form("chat_prompt_form", clear_on_submit=True):
        #col1, col2 = st.columns([4, 1])  # Adjust width ratio if needed


        prompt = st.text_input(
                label="",
                placeholder="Ask Boltz Agent...",
                key="chat_prompt_input"
            )

        submitted = st.form_submit_button("Ask")

    if submitted and prompt:
        st.session_state.init_prompt = prompt
        st.switch_page("pages/phi_chatbot.py")


def chatbot_ui_floating():
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []

    if 'show_chat' not in st.session_state:
        st.session_state.show_chat = False

    # Inject CSS for floating chat
    st.markdown("""
        <style>
        .floating-chat {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 320px;
            z-index: 9999;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            border-radius: 10px;
            overflow: hidden;
            font-family: Arial, sans-serif;
        }
        .chat-header {
            background-color: #4CAF50;
            color: white;
            padding: 10px;
            font-weight: bold;
            cursor: pointer;
        }
        .chat-box {
            background-color: #f9f9f9;
            padding: 10px;
            max-height: 250px;
            overflow-y: auto;
        }
        .user-msg {
            color: #1f77b4;
            margin-bottom: 8px;
        }
        .bot-msg {
            color: #ff7f0e;
            margin-bottom: 8px;
        }
        .chat-input {
            padding: 10px;
            background: white;
            border-top: 1px solid #ccc;
        }
        </style>
    """, unsafe_allow_html=True)

    # Floating chat container
    with st.container():
        st.markdown('<div class="floating-chat">', unsafe_allow_html=True)

        # Toggle header
        toggle_text = "🤖 Boltz Agent (click to hide)" if st.session_state.show_chat else "🤖 Boltz Agent (click to show)"
        if st.button(toggle_text, key="toggle_chat"):
            st.session_state.show_chat = not st.session_state.show_chat
            st.rerun()

        if st.session_state.show_chat:
            # Display chat history
            messages_html = "<div class='chat-box'>"
            for role, message in st.session_state.chat_history:
                if role == "🧑":
                    messages_html += f"<div class='user-msg'><b>You:</b> {message}</div>"
                else:
                    messages_html += f"<div class='bot-msg'><b>Bot:</b> {message}</div>"
            messages_html += "</div>"
            st.markdown(messages_html, unsafe_allow_html=True)

            # Input form
            with st.form(key="chat_form", clear_on_submit=True):
                user_input = st.text_input("Ask me something...", label_visibility="collapsed")
                send_clicked = st.form_submit_button("Send")

            if send_clicked and user_input:
                st.session_state.chat_history.append(("🧑", user_input))

                conversation_history = "\n".join(
                    [f"{role}: {message}" for role, message in st.session_state.chat_history])
                result = agent_executor.invoke({"input": conversation_history})  # Your agent here
                response = result["output"]

                st.session_state.chat_history.append(("🤖", response))
                st.rerun()

            elif send_clicked and not user_input:
                st.warning("Please enter some text.")

        st.markdown('</div>', unsafe_allow_html=True)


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


def get_data_from_postgre_db_as_df(query, connection_parameters):
    df = pd.DataFrame()
    try:
        with psycopg2.connect(**connection_parameters) as db_connection:

            with db_connection.cursor() as db_cursor:
                db_cursor.execute(query)
                results = db_cursor.fetchall()
                # print(results)
                column_names = [desc[0] for desc in db_cursor.description]
                # for row in results:
                #     print(", ".join([str(x) for x in row]))
                df = pd.DataFrame(results, columns=column_names)
    except Exception as exp:
        print(f"Exception :: {exp}")
    return df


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


def execute_db_write(query, connection_parameters):
    try:
        with psycopg2.connect(**connection_parameters) as db_connection:

            with db_connection.cursor() as db_cursor:
                db_cursor.execute(query)
                # print(db_cursor.statusmessage)
                db_connection.commit()
        return True
    except Exception as exp:
        print(f"Exception :: {exp}")
        return False
