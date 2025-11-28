from dotenv import load_dotenv
import os
import certifi
from src.helper import load_pdf_file, filter_to_minimal_docs, text_split, download_hugging_face_embeddings
from pinecone import Pinecone
from pinecone import ServerlessSpec 
from langchain_pinecone import PineconeVectorStore

# Fix SSL certificate verification issues
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

load_dotenv()


PINECONE_API_KEY=os.environ.get('PINECONE_API_KEY')
GOOGLE_API_KEY=os.environ.get('GOOGLE_API_KEY')

os.environ["PINECONE_API_KEY"] = PINECONE_API_KEY
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

print("🔧 Environment configured successfully")
print(f"✓ Pinecone API Key: {'*' * 20}{PINECONE_API_KEY[-4:]}")
print(f"✓ Google API Key: {'*' * 20}{GOOGLE_API_KEY[-4:]}")


print("\n📚 Loading PDF documents...")
extracted_data=load_pdf_file(data='data/')
print(f"✓ Loaded {len(extracted_data)} documents")

print("\n🔄 Filtering and processing documents...")
filter_data = filter_to_minimal_docs(extracted_data)
text_chunks=text_split(filter_data)
print(f"✓ Created {len(text_chunks)} text chunks")

print("\n🤖 Initializing HuggingFace embeddings (sentence-transformers/all-MiniLM-L6-v2)...")
try:
    embeddings = download_hugging_face_embeddings()  # Now using Gemini embeddings (768 dimensions)
    print("✓ HuggingFace embeddings initialized successfully")
except Exception as e:
    print(f"❌ Error initializing embeddings: {e}")
    raise

print("\n📍 Connecting to Pinecone...")
pinecone_api_key = PINECONE_API_KEY
try:
    pc = Pinecone(api_key=pinecone_api_key)
    print("✓ Connected to Pinecone successfully")
except Exception as e:
    print(f"❌ Error connecting to Pinecone: {e}")
    raise



index_name = "medical-chatbot"  # change if desired

print(f"\n🔍 Checking for existing index '{index_name}'...")
try:
    # Delete existing index if it exists with wrong dimensions
    if pc.has_index(index_name):
        print(f"⚠️  Found existing index '{index_name}'")
        print(f"🗑️  Deleting existing index to recreate with correct dimensions...")
        pc.delete_index(index_name)
        print("✓ Index deleted successfully")
        # Wait a bit for deletion to complete
        import time
        time.sleep(5)
    else:
        print(f"✓ No existing index found")
except Exception as e:
    print(f"⚠️  Error checking/deleting index: {e}")
    print("Continuing to create new index...")

# Create new index with Gemini embedding dimensions (768)
print(f"\n🏗️  Creating new index '{index_name}' with dimension 384 for HuggingFace embeddings...")
try:
    pc.create_index(
        name=index_name,
        dimension=384,  # sentence-transformers/all-MiniLM-L6-v2 uses 384 dimensions
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )
    print("✓ Index created successfully")
    
    # Wait for index to be ready
    import time
    print("⏳ Waiting for index to be ready...")
    time.sleep(10)
    
except Exception as e:
    print(f"❌ Error creating index: {e}")
    raise

print(f"\n📤 Uploading {len(text_chunks)} document chunks to Pinecone...")
try:
    docsearch = PineconeVectorStore.from_documents(
        documents=text_chunks,
        index_name=index_name,
        embedding=embeddings, 
    )
    print(f"✅ Successfully uploaded {len(text_chunks)} document chunks to Pinecone!")
    print("\n🎉 Index creation and data upload completed successfully!")
    print(f"📊 Index: {index_name}")
    print(f"📏 Dimension: 768 (Gemini embeddings)")
    print(f"📚 Total chunks: {len(text_chunks)}")
except Exception as e:
    print(f"❌ Error uploading documents: {e}")
    raise