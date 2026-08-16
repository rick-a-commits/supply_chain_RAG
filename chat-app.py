# importing libraries
import os
from dotenv import load_dotenv
import streamlit as st

# import client libraries
from openai import OpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

from datetime import datetime


def main():
    try:
        load_dotenv()
        azure_endpoint = os.getenv("AZURE_PROJECT_ENDPOINT")
        model_deployment = os.getenv("MODEL_DEPLOYMENT_NAME")
        vs_carriers_id = os.getenv("vs_carriers_id")
        vs_warehouses_id = os.getenv("vs_warehouses_id")
        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(), "https://ai.azure.com/.default"
        )

        client = OpenAI(
            base_url=azure_endpoint,
            api_key=token_provider,
        )

        st.header("Supply Chain Document Assistant")
        st.subheader("Get timely answers about our Transport Carrier and Warehouse contracts")

        if "last_response_id" not in st.session_state:
            st.session_state.last_response_id = None
        if "messages" not in st.session_state:
            st.session_state.messages = []

        for msg in st.session_state.messages:
            st.chat_message(msg["role"]).write(msg["content"])

        input_text = st.chat_input()

        if input_text:
            st.session_state.messages.append({"role": "user", "content": input_text})
            st.chat_message("user").write(input_text)

            now = datetime.now()

            response = client.responses.create(
                model=model_deployment,
                instructions=(
                    f"Today is {now.strftime('%Y-%m-%d')}. "
                    "You are an assistant that answers questions about our internal contract documents. "
                    "When determining if a contract is valid or expired, compare its end date against today. "
                    "Rules: (1) If end date is present and AFTER today, mark VALID. "
                    "(2) If end date is present and BEFORE today, mark EXPIRED. "
                    "(3) If end date is missing or unclear, say 'end date not found' and mark UNKNOWN — do NOT guess from the start date. "
                    "If the question is beyond the contract documents, use web search or say 'This question is beyond my knowledge.' "
                    "Do not make up answers."
                ),
                input=input_text,
                tools=[
                    {"type": "file_search", "vector_store_ids": [vs_carriers_id, vs_warehouses_id]},
                    {"type": "web_search"},
                ],
                previous_response_id=st.session_state.last_response_id,
            )

            st.session_state.messages.append({"role": "assistant", "content": response.output_text})
            st.chat_message("assistant").write(response.output_text)
            st.session_state.last_response_id = response.id

    except Exception as e:
        st.error(f"Error: {e}")


if __name__ == "__main__":
    main()