# Enterprise HR Policy Assistant 🏢🛡️

An enterprise-grade, source-citing conversational HR Policy Assistant built with **LangChain / LangGraph**, **Qdrant hybrid retrieval**, **Google Model Armor security guardrails**, **dynamic LLM routing**, and **Azure for Students (Free Tier)** cloud deployment.

---

## 🌟 Architecture Overview

```mermaid
flowchart TD
    User([Employee Query]) --> Armor[Model Armor Guardrail]
    Armor -- "Violates Policy / PII / Injection" --> Blocked[403 Security Alert]
    Armor -- "Safe" --> Scope[HR Scope Verification]
    Scope -- "Out of Scope" --> ScopeOut[400 Scope Guidance]
    Scope -- "In Scope" --> Cache{Semantic Cache Hit?}
    Cache -- "Yes (>0.92 Sim)" --> InstantAnswer[Instant Response <50ms]
    Cache -- "No" --> HybridRetriever[Hybrid Dense Vector + BM25 Search]
    
    subgraph Ingestion & Knowledge Base
        Docs[PDF, DOCX, PPTX Policies] --> Chunker[Hierarchical Chunker]
        Chunker --> Qdrant[(Qdrant Vector DB)]
    end
    
    Qdrant -.-> HybridRetriever
    HybridRetriever --> Rerank[Cross-Encoder Reranker]
    Rerank --> Router{LLM Router & Fallback}
    Router -->|Primary| Gemini[Gemini 1.5 Flash / Azure OpenAI]
    Router -->|Fallback| LocalSynthesizer[Deterministic Resilient Extractor]
    Gemini --> Citations[Source-Cited Answer with Exact Documents]
    LocalSynthesizer --> Citations
    Citations --> StoreCache[Store in Semantic Cache]
    StoreCache --> UI[Streamlit Enterprise Interface]
```

---

## 🚀 Quick Start (Local & Free Tier)

### 1. Clone & Setup Environment

```bash
cd hr-policy-assistant
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` (Zero billing required! Works with Google Gemini free API or local SentenceTransformers):
```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
QDRANT_MODE=local
QDRANT_LOCAL_PATH=./data/qdrant_db
```

### 3. Generate Sample Documents & Ingest Data

Generates sample policies in PDF, DOCX, and PPTX formats, extracts chunks, and indexes into Qdrant:
```bash
python scripts/ingest_docs.py
```

### 4. Launch the Streamlit Interface

```bash
streamlit run ui/app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 📚 Curriculum & Feature Implementation

### Phase 1: Hybrid RAG
- **Multi-Format Ingestion**: Parsers for `.docx`, `.pdf`, and `.pptx` (`src/ingestion/document_loader.py`).
- **Hierarchical Chunking**: Enriches each chunk with document title, section heading, page/slide number, and unique citation IDs (`src/ingestion/chunker.py`).
- **Qdrant Hybrid Vector Store**: Cosine dense similarity paired with BM25 keyword search and Reciprocal Rank Fusion (RRF) (`src/retrieval/hybrid_retriever.py`).
- **Neural Reranking**: Cross-Encoder (`ms-marco-TinyBERT-L-2-v2` / FlashRank) for high-precision passage scoring (`src/retrieval/reranker.py`).
- **Traceable RAG Graph**: State graph tracking retrieval latency, scores, and intermediate steps (`src/agent/hr_graph.py`).

### Phase 2: AI Security & Guardrails
- **Model Armor Guardrail**: Defense against direct prompt injections, jailbreaks, PII leakage (SSNs, credit cards), and malicious intent (`src/security/model_armor.py`).
- **HR Scope Guardrail**: Validates that queries belong strictly to HR policy domains; rejects coding, trivia, or homework requests (`src/security/scope_guardrail.py`).
- **Semantic Caching**: In-memory / vector caching of frequent queries (e.g. sick leave allowances), responding in `<50ms` at 0 API cost (`src/security/semantic_cache.py`).
- **LLM Routing & Resilient Fallback**: Graceful failover between Gemini, Azure OpenAI, and an offline deterministic policy extractor (`src/security/llm_router.py`).
- **Red Teaming Suite**: Automated attack simulation across 5 adversarial vectors (`scripts/run_red_team.py`).
- **RAG Triad Evaluations**: Measures Retrieval Precision, Faithfulness, and Citation Accuracy against golden benchmarks (`scripts/run_evals.py`).

### Phase 3: Cloud Deployment (Azure for Students)
- **Production Dockerfile**: Multi-stage build with non-root security user and built-in healthchecks (`Dockerfile`).
- **CI/CD Pipeline**: GitHub Actions workflow deploying to Azure Container Apps with Azure Key Vault secret injection (`.github/workflows/deploy-azure.yml`).
- **One-Click Cleanup**: Scripts to tear down cloud resources to ensure student credit quotas are never exceeded (`scripts/azure_cleanup.ps1`).

---

## 🎓 Microsoft Azure for Students: Step-by-Step Guide

### Step 1: Create Your Azure for Students Account (No Credit Card Required)
1. Go to [https://azure.microsoft.com/free/students/](https://azure.microsoft.com/free/students/)
2. Click **Start free**.
3. Sign in with your university/school email address (`.edu` or institutional email).
4. Verify your academic status via email or institution portal.
5. Once approved, you receive **\$100 in Azure credits** valid for 12 months, plus free access to **Azure Container Apps** (180,000 vCPU-seconds and 360,000 GiB-seconds free every month) and **Azure App Service (F1 Free Tier)**.

### Step 2: Install Azure CLI & Login
```powershell
# Install Azure CLI on Windows (if not already installed)
winget install -e --id Microsoft.AzureCLI

# Sign in to Azure
az login
```
Select your student account in the browser. Verify your subscription:
```powershell
az account list --output table
```

### Step 3: Run Automated Provisioning Script
Run the automated PowerShell script to create your Resource Group, Azure Key Vault, and Service Principal:
```powershell
.\scripts\azure_setup.ps1
```
The script will output a JSON block for GitHub Actions OAuth authentication.

### Step 4: Configure GitHub Repository Secrets
In your GitHub repository, navigate to **Settings > Secrets and variables > Actions** and add:
- `AZURE_CREDENTIALS`: Paste the complete JSON output from `azure_setup.ps1`.
- `GEMINI_API_KEY`: Your Google Gemini API key.

### Step 5: Teardown & Resource Cleanup
When done testing, run:
```powershell
.\scripts\azure_cleanup.ps1
```
This terminates all deployed cloud resources and ensures your \$100 student balance remains intact!

