import streamlit as st
import os
import sys

# 1. CONFIG MUST BE FIRST
st.set_page_config(page_title="DocuMind AI", page_icon="🧠", layout="wide")

# 2. Add Project Root to Path
try:
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
except Exception as e:
    st.error(f"System Path Error: {e}")

# 3. Import Custom Modules
try:
    from app.core.ingest import ingest_single_pdf
    from app.agents.extractor import extract_rfp_data
    from app.agents.writer import generate_response
    from app.pdf_maker import save_proposal_as_pdf
    
    # --- NEW: Import Logger ---
    from app.utils.logger import get_logger
    logger = get_logger("Frontend")
    
except ImportError as e:
    st.error(f"Import Error: {e}")
    st.stop()

# Log Startup
logger.info("DocuMind Interface initialized.")

# --- SIDEBAR ---
with st.sidebar:
    st.title("🧠 DocuMind Controls")
    
    # Section 1: Teach AI
    st.header("1. Upload History")
    uploaded_kb = st.file_uploader("Drop 'Winning Bid' PDF", type="pdf", key="kb")
    if uploaded_kb and st.button("Ingest PDF"):
        with st.spinner("Processing..."):
            save_path = f"data/knowledge_base/{uploaded_kb.name}"
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, "wb") as f:
                f.write(uploaded_kb.getbuffer())
            
            logger.info(f"Attempting to ingest: {uploaded_kb.name}")
            
            if ingest_single_pdf(save_path):
                logger.info(f"Successfully ingested: {uploaded_kb.name}")
                st.success(f"Learned: {uploaded_kb.name}")
            else:
                logger.error(f"Ingestion failed for: {uploaded_kb.name}")
                st.error("Ingestion failed")

    st.markdown("---")

    # Section 2: Analyze RFP
    st.header("2. Analyze RFP")
    uploaded_rfp = st.file_uploader("Drop 'Target RFP' PDF", type="pdf", key="rfp")
    if uploaded_rfp and st.button("Extract Data"):
        with st.spinner("Scanning..."):
            save_path = f"data/rfps/{uploaded_rfp.name}"
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, "wb") as f:
                f.write(uploaded_rfp.getbuffer())
            
            logger.info(f"Starting extraction for: {uploaded_rfp.name}")
            data = extract_rfp_data(save_path)
            
            # Save to session
            st.session_state['rfp_data'] = data
            logger.info(" RFP Extraction completed successfully.")
            st.success("Extraction Done")

# --- MAIN AREA ---
st.title("📄 DocuMind Interface")

# Display RFP Data
rfp_context_str = ""
if 'rfp_data' in st.session_state:
    data = st.session_state['rfp_data']
    
    # Create hidden context for AI
    rfp_context_str = f"""
    CONTEXT FROM NEW RFP:
    - Client: {data.get('client_name', 'Unknown')}
    - Project: {data.get('project_title', 'Unknown')}
    - Budget: {data.get('budget', 'Unknown')}
    - Deadline: {data.get('deadline', 'Unknown')}
    - Tech Stack: {data.get('tech_stack', 'Unknown')}
    """

    with st.expander(" Extracted RFP Requirements (AI is aware of this)", expanded=True):
        st.json(data)

st.divider()

# Chat Interface
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- CHAT LOGIC ---
if prompt := st.chat_input("Ask DocuMind to write a proposal section..."):
    # 1. Show User Message
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    logger.info(f"User Query: {prompt}")

    # 2. Build Smart Prompt
    full_prompt = f"""
    {rfp_context_str}
    
    USER INSTRUCTION:
    {prompt}
    """

    with st.chat_message("assistant"):
        with st.spinner("Writing..."):
            try:
                response = generate_response(full_prompt)
                
                st.markdown(response)
                st.session_state['last_response'] = response
                st.session_state.messages.append({"role": "assistant", "content": response})
                logger.info(" AI Response generated successfully.")
            except Exception as e:
                logger.error(f"AI Generation Error: {e}")
                st.error(f"AI Error: {e}")

# Download Button
if 'last_response' in st.session_state:
    if st.button(" Generate PDF"):
        filename = "DocuMind_Draft.pdf"
        try:
            save_proposal_as_pdf(st.session_state['last_response'], filename)
            logger.info(f"PDF Generated: {filename}")
            
            with open(filename, "rb") as f:
                st.download_button("Download PDF", f, file_name="Final_Proposal.pdf")
        except Exception as e:
            logger.error(f" PDF Generation Error: {e}")
            st.error("Failed to generate PDF")