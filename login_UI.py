import json
import requests
import streamlit as st
from msal import ConfidentialClientApplication
import msal
import time

client_id = st.secrets["CLIENT_ID"]
tenant_id = st.secrets["TENANT_ID"]
client_secret = st.secrets["CLIENT_SECRET"]
authority_url = f"https://login.microsoftonline.com/{tenant_id}"
AZURE_SCOPE = ["User.Read"]
AZURE_REDIRECT_URI = st.secrets["REDIRECT_URI"]
boltz_groupid = "937d3c86-8490-47c8-8296-db5b8cab5e2b"


def login_ui():
    app = ConfidentialClientApplication(
        client_id=client_id,
        client_credential=client_secret,
        authority=authority_url,
    )
    if "token" not in st.session_state:
        code = st.query_params.get('code')

        if not code:
            # Redirect to the Azure AD login page
            auth_url = app.get_authorization_request_url(
                scopes=AZURE_SCOPE,
                redirect_uri=AZURE_REDIRECT_URI,
            )

            st.query_params.clear()
            # Clear query params to avoid issues
            st.write("Redirecting for authentication...")
            st.markdown(f"<meta http-equiv='refresh' content='0; url={auth_url}'>", unsafe_allow_html=True)

        else:
            # Process the authorization code
            code = st.query_params.get('code')
            result = app.acquire_token_by_authorization_code(
                code=code,  # Get the first code from the query params
                scopes=AZURE_SCOPE,
                redirect_uri=AZURE_REDIRECT_URI,
            )

            if "access_token" in result:
                st.query_params.clear()
                st.session_state['logged_in'] = True
                st.session_state.token = result["access_token"]
                user_info = requests.get(
                    "https://graph.microsoft.com/v1.0/me",
                    headers={"Authorization": f"Bearer {st.session_state.token}"}
                ).json()
                groups_response = requests.get(f'https://graph.microsoft.com/v1.0/me/memberOf',
                                               headers={"Authorization": f"Bearer {st.session_state.token}"})
                groups = groups_response.json()['value']
                is_member_of_boltz_group = any(group['id'] == boltz_groupid for group in groups)

                if is_member_of_boltz_group:
                    st.session_state.ags = True
                else:
                    st.session_state.ags = False
                if "displayName" in user_info:
                    st.session_state.user_name = user_info["displayName"]  # Store the user name
                    st.success("Logged in successfully!")
                    st.title(f"Welcome: {st.session_state.get('user_name', 'User')}!")

                else:
                    st.error("Failed to retrieve user information.")

            else:
                st.error("Authentication failed. Please try again.")

    else:
        # User is authenticated, display the chatbot interface
        st.success("Logged in successfully!")
        st.title(f"Welcome:{st.session_state.get('user_name', 'User')}!")


def init_msal_app():
    return msal.ConfidentialClientApplication(
        client_id,
        client_credential=client_secret,  # Add your client secret here
        authority=authority_url
    )


def get_access_token():
    # Check if token exists and is valid
    token = st.session_state.get('token', None)
    if token and token['expires_at'] > int(time.time()):
        # Token is valid
        return token['access_token']

    # Token expired or not found, attempt to refresh
    if token and 'refresh_token' in token:
        msal_app = init_msal_app()
        new_token = msal_app.acquire_token_by_refresh_token(token['refresh_token'], AZURE_SCOPE)

        if 'access_token' in new_token:
            # Store new token in session
            st.session_state['token'] = new_token
            return new_token['access_token']
        else:
            st.warning("Session expired, please log in again.")

    return None
