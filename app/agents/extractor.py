import os
import re
import json
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel, Field

os.environ["TOKENIZERS_PARALLELISM"] = "false"

load_dotenv()

class RFPStructure(BaseModel):
    client_name: str = Field(description="Name of the company/agency issuing the RFP")
    project_title: str = Field(description="Title of the project")
    deadline: str = Field(description="Submission deadline")
    budget: str = Field(description="Budget or 'Not Specified'")
    scope_of_work: str = Field(description="Summary of work required")
    technical_requirements: list[str] = Field(description="Tech stack & certifications")
    key_deliverables: list[str] = Field(description="Items to deliver")
    evaluation_criteria: list[str] = Field(description="Grading criteria")

def clean_text(text):
    """
    Fixes weird PDF spacing and newlines.
    """
    text = text.replace('\n', ' ')
    # Fix spaced out characters 
    text = re.sub(r'(\b\w)\s+(\w)\s+(\w)\s+(\w)\b', r'\1\2\3\4', text)
    return text[:15000]

def extract_json_from_string(text):
    """
    Robustly finds JSON in a string, removing Markdown and extra text.
    """
    # 1. Strip Markdown Code Blocks 
    text = re.sub(r"```json", "", text)
    text = re.sub(r"```", "", text)
    
 
    try:
        match = re.search(r"(\{.*\})", text, re.DOTALL)
        if match:
            json_str = match.group(1)
            return json.loads(json_str)
        else:
            return {"error": "No JSON object found in LLM response"}
    except json.JSONDecodeError as e:
        return {"error": f"JSON Decode Error: {e}"}

def extract_rfp_data(pdf_path: str):
    print(f" Processing: {pdf_path}")
    
    if not os.path.exists(pdf_path):
        return {"error": "File not found"}
        
    try:
        loader = PyPDFLoader(pdf_path)
        pages = loader.load()
    except Exception as e:
        return {"error": f"Failed to load PDF: {str(e)}"}
    
    if not pages:
        return {"error": "PDF is empty"}

    # Clean the text
    raw_text = "\n".join([p.page_content for p in pages[:15]])
    cleaned_text = clean_text(raw_text)
    
    # Setup LLM
    llm = ChatGroq(
        temperature=0,
        model_name="llama-3.3-70b-versatile", 
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    # Prompt: strict instructions
    prompt = PromptTemplate(
        template="""
        You are a Data Extraction Bot.
        Extract the following fields from the RFP text.
        
        Fields:
        - client_name
        - project_title
        - deadline
        - budget
        - scope_of_work (2 sentence summary)
        - technical_requirements (list)
        - key_deliverables (list)
        - evaluation_criteria (list)
        
        OUTPUT RULES:
        1. Return ONLY valid JSON.
        2. Do NOT use Markdown code blocks.
        3. Do NOT add any text before or after the JSON.
        
        RFP TEXT:
        {text}
        """,
        input_variables=["text"]
    )
    
    print("Analyzing document...")
    chain = prompt | llm | StrOutputParser()
    
    try:
        response_str = chain.invoke({"text": cleaned_text})
        data = extract_json_from_string(response_str)
        return data
    except Exception as e:
        print(f" Error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    print("Run via interface.")