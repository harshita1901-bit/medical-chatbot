import streamlit as st
import openai
import json
import os
from dotenv import load_dotenv

# --- Load Environment Variables ---
# This line loads the PPLX_API_KEY from your .env file for local development
load_dotenv()

# --- Configuration ---
st.set_page_config(
    page_title="Vitalis - AI Health Assistant",
    page_icon="⚕️",
    layout="centered",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Styling ---
st.markdown("""
<style>
    .stApp { background-color: #FFFFFF; }
    /* User chat bubble */
    .st-emotion-cache-1c7y2kd { background-color: #F0F8FF; border-radius: 10px; padding: 12px; border: 1px solid #E0E0E0; }
    /* AI chat bubble container */
    .st-emotion-cache-4oy321 { width: 100%; }
    /* Expander text */
    .st-emotion-cache-1h9usn1 p { font-size: 1rem; }
    /* The disclaimer text style */
    .disclaimer { font-size: 0.8rem; color: #666666; text-align: center; padding: 10px; background-color: #FAFAFA; border-radius: 8px; margin-top: 15px; border: 1px solid #E0E0E0; }
</style>
""", unsafe_allow_html=True)

# --- Constants & Helper Functions ---
SAFETY_DISCLAIMER = "⚠️ This is an AI-powered tool for informational purposes only. It is not a substitute for professional medical advice or emergency care."

def get_api_key():
    """Gets the Perplexity API key from the environment variable."""
    return os.getenv("PPLX_API_KEY")

def get_perplexity_response(api_key, user_input, chat_history):
    """
    Queries the Perplexity model. It will respond conversationally to general questions
    and provide a structured JSON for medical symptom queries.
    """
    try:
        # Initialize the OpenAI client, pointing it to Perplexity's API endpoint
        client = openai.OpenAI(api_key=api_key, base_url="https://api.perplexity.ai")
    except Exception as e:
        return f'{{"error": "Authentication Error: Could not configure API key. Details: {e}"}}'

    # **MODIFIED SYSTEM PROMPT for conversational flexibility**
    system_prompt = f"""
    You are 'Vitalis', a friendly, empathetic, and highly conversational AI Health Assistant.

    **Your Core Task:**
    Your primary function is to act as a medical symptom checker. When a user describes medical symptoms, you MUST respond ONLY with a single, valid JSON object.

    **Conversational Interaction:**
    However, you are also a great conversationalist.
    - If the user's input is NOT a description of medical symptoms (e.g., "Hello", "How are you?", "What's the weather like?", "Who are you?"), you MUST respond in a natural, friendly, conversational manner. DO NOT use JSON for these conversational replies.
    - Maintain a warm and caring tone throughout the conversation.

    **JSON Structure for Medical Symptoms:**
    When you identify a medical query, use this exact JSON structure:
    {{
      "identified_system": "The body system you identified (e.g., Respiratory, Neurological)",
      "is_emergency": boolean,
      "emergency_message": "A direct and urgent recommendation to seek immediate help.",
      "possible_causes": ["Cause 1", "Cause 2"],
      "home_care": ["Suggestion 1", "Suggestion 2"],
      "when_to_see_doctor": ["Condition 1", "Condition 2"]
    }}

    **Rules for Medical Queries:**
    1.  **Analyze and Identify:** Based on the symptoms, identify the most relevant body system for the `identified_system` field.
    2.  **Emergency Check:** If symptoms suggest an emergency (e.g., chest pain, difficulty breathing, stroke signs), set `is_emergency` to `true` and fill `emergency_message`. Leave other keys empty.
    3.  **Non-Emergency:** If it's not an emergency, set `is_emergency` to `false` and populate the other fields with safe, first-aid level advice.
    """

    # Construct the messages list for the API call
    messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_history:
        # Ensure the role is either 'user' or 'assistant'
        role = "assistant" if msg["role"] == "model" else msg["role"]
        messages.append({"role": role, "content": msg["parts"][0]})
    messages.append({"role": "user", "content": user_input})

    try:
        response = client.chat.completions.create(
            model="sonar",  # Using a powerful online model from Perplexity
            messages=messages,
            temperature=0.8,
            top_p=1,
            max_tokens=2048
        )
        return response.choices[0].message.content
    except Exception as e:
        # Return error in a way that can be parsed or displayed
        return f'I seem to have encountered an issue: {e}. Please try again.'


def display_response(response_text):
    """
    Displays the AI's response. It will try to parse it as JSON for a structured
    medical output, and if it fails, it will display it as plain text for
    a conversational reply.
    """
    try:
        # Try to parse the response as JSON (for medical queries)
        clean_response = response_text.strip().replace("```json", "").replace("```", "")
        data = json.loads(clean_response)

        # Handle structured JSON data from a medical query
        if data.get("error"):
            st.error(data["error"])
            return

        if data.get("is_emergency"):
            st.error(f"**Medical Alert:** {data.get('emergency_message')}")
        else:
            st.info(f"**Identified System:** {data.get('identified_system', 'N/A')}")

            with st.expander("**Common Possible Causes**", expanded=True):
                causes = data.get("possible_causes", [])
                if causes:
                    for cause in causes: st.markdown(f"- {cause}")
                else:
                    st.markdown("No specific common causes were identified.")

            with st.expander("**Home Care Suggestions**", expanded=True):
                care_items = data.get("home_care", [])
                if care_items:
                    for care in care_items: st.markdown(f"• {care}")
                else:
                    st.markdown("No specific home care suggestions available.")

            st.warning("**When to See a Doctor**")
            doctor_items = data.get("when_to_see_doctor", [])
            if doctor_items:
                for condition in doctor_items: st.markdown(f"- {condition}")
            else:
                 st.markdown("Always consult a doctor if you are concerned.")

        # Add disclaimer only for medical-style responses
        st.markdown(f'<div class="disclaimer">{SAFETY_DISCLAIMER}</div>', unsafe_allow_html=True)

    except json.JSONDecodeError:
        # If JSON parsing fails, it's a conversational reply. Display as plain text.
        st.markdown(response_text)

# --- Streamlit UI ---
st.title("⚕️ Vitalis - AI Health Assistant")
st.markdown("Hello! I'm Vitalis. You can describe your medical symptoms for a structured analysis, or just have a friendly chat. How can I help you today?")

with st.sidebar:
    st.title("About Vitalis")
    st.info("This chatbot uses AI to identify the relevant body system based on your symptoms and provides informational advice. It can also chat about non-medical topics. Remember, I am not a substitute for a professional medical diagnosis.")

# Initialize or retrieve the API key
perplexity_api_key = get_api_key()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            # Display either the structured response or plain text
            display_response(message["content"])

# Main chat input
if prompt := st.chat_input("Describe your symptoms or say hello..."):
    if not perplexity_api_key:
        st.error("`PPLX_API_KEY` not found. Please ensure it's set up correctly in your environment or secrets.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                # Prepare the history in the format Perplexity expects
                api_history = [
                    {"role": "assistant" if m["role"] == "assistant" else "user", "parts": [m["content"]]}
                    for m in st.session_state.messages[:-1]
                ]
                response_text = get_perplexity_response(perplexity_api_key, prompt, api_history)
                display_response(response_text)

        st.session_state.messages.append({"role": "assistant", "content": response_text})