import os
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

DB_PATH = "chroma_db"

def get_vectorstore():
    embedding_function = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return Chroma(persist_directory=DB_PATH, embedding_function=embedding_function)

def generate_response(query_text):
    """
    Generates a proposal response using BOTH:
    1. The Knowledge Base (Past Proposals)
    2. The New RFP Details (Provided in the query)
    """
    
    # 1. Setup Vector DB Retrieval
    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3}) 

    # 2. Setup LLM (Llama 3)
    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.3, # Keep it creative but factual
        api_key=os.getenv("GROQ_API_KEY")
    )


    template = """
    You are a Senior Proposal Manager. You are writing a bid for a NEW project.
    
    SOURCE 1 (Our Past Successes - Use this for style and capability proof):
    {context}
    
    SOURCE 2 (The New Project Requirements):
    {question}
    
    INSTRUCTIONS:
    - Write a professional response for the "New Project" described in Source 2.
    - Use "Source 1" to prove we have done similar work before.
    - If Source 2 contains specific client names or budgets, USE THEM.
    - Do not say "I don't have enough data." If you lack info, make a reasonable professional assumption based on the past work.
    
    WRITE THE RESPONSE NOW:
    """

    custom_rag_prompt = PromptTemplate.from_template(template)

    # 4. Build the Chain
    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)

    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | custom_rag_prompt
        | llm
        | StrOutputParser()
    )

    # 5. Run it
    return rag_chain.invoke(query_text)

if __name__ == "__main__":
    print(generate_response("Write a intro for a fintech project."))