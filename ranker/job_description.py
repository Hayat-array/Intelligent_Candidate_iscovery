"""
Job Description definition for the Redrob AI Candidate Ranking Challenge.

This module holds the structured JD and the list of AI-core skills
that are evaluated during scoring.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Set

# ─────────────────────────────────────────────────────────────────────────────
# JOB DESCRIPTION (sourced from job_description.docx — AI Product Company)
# Role: Senior AI/ML Engineer / AI Product Builder
# ─────────────────────────────────────────────────────────────────────────────

JD_TEXT = """
Role: Senior AI Engineer / Machine Learning Engineer
Company: AI-first product company (Series B, 200-500 employees)
Location: India (Remote/Hybrid preferred)

About the Role:
We are building next-generation AI products and need engineers who deeply
understand modern machine learning, large language models, and can translate
research into production-grade systems. You will work across the full ML
lifecycle — data, training, evaluation, deployment, and monitoring.

Key Responsibilities:
- Design and implement ML pipelines for training and inference
- Fine-tune and deploy large language models (LLMs) for domain-specific tasks
- Build and maintain RAG (Retrieval-Augmented Generation) systems
- Work with embeddings, vector databases (Pinecone, Weaviate, FAISS)
- Implement NLP solutions including text classification, NER, summarization
- Develop computer vision systems (object detection, image classification)
- Build MLOps infrastructure: experiment tracking, model registry, CI/CD
- Collaborate with product and research teams to ship AI features
- Mentor junior engineers and contribute to technical direction

Required Skills (CORE — must have 3+ of these):
- Python (advanced)
- Machine Learning / Deep Learning
- NLP / Natural Language Processing
- Large Language Models (LLMs) / GPT / Transformers
- Fine-tuning LLMs / LoRA / PEFT
- PyTorch / TensorFlow
- Computer Vision / Image Classification / Object Detection
- MLOps / Experiment Tracking
- Vector Databases / Embeddings / RAG
- Speech Recognition / Text-to-Speech (TTS)
- GANs / Generative AI
- Scikit-learn / XGBoost

Preferred Skills (BONUS):
- AWS / GCP / Azure (cloud platforms)
- Docker / Kubernetes
- FastAPI / Flask (model serving)
- Apache Spark / Kafka (data pipelines)
- SQL / NoSQL databases
- Weights & Biases / MLflow
- BentoML / Triton
- GitHub (high activity score)
- FAISS / Milvus / Pinecone (vector DBs)

Experience:
- 3–10 years preferred (quality over quantity)
- Demonstrable AI/ML projects or GitHub contributions
- Industry experience in tech or AI companies preferred

Education:
- CS, Engineering, Mathematics, or related field
- Tier-1 or Tier-2 institution preferred (not a dealbreaker)

Behavioral Traits:
- Ownership mindset — ships things end to end
- Collaborative, clear communicator
- Actively engaged (responds to recruiters, high profile activity)
- Open to work and relocating
- Short notice period a plus
"""

# ─────────────────────────────────────────────────────────────────────────────
# Structured feature extraction from the JD
# ─────────────────────────────────────────────────────────────────────────────

# Core AI/ML skills — matches score heavily on these
AI_CORE_SKILLS: Set[str] = {
    # ML & Deep Learning
    "machine learning", "ml", "deep learning", "dl",
    "neural networks", "neural network",
    # NLP
    "nlp", "natural language processing", "text classification",
    "named entity recognition", "ner", "summarization", "transformers",
    "bert", "gpt", "t5",
    # LLMs
    "llm", "llms", "large language models", "large language model",
    "fine-tuning llms", "fine tuning llms", "lora", "peft", "qlora",
    "langchain", "llamaindex", "openai",
    # Computer Vision
    "computer vision", "image classification", "object detection",
    "image segmentation", "yolo", "opencv",
    # Audio / Speech
    "speech recognition", "asr", "tts", "text-to-speech", "text to speech",
    "whisper",
    # Frameworks
    "pytorch", "tensorflow", "keras", "jax", "hugging face", "huggingface",
    # MLOps
    "mlops", "mlflow", "kubeflow", "weights & biases", "wandb",
    "experiment tracking", "model registry",
    # Vector / RAG
    "vector database", "embeddings", "faiss", "pinecone", "weaviate",
    "chromadb", "milvus", "rag", "retrieval augmented generation",
    # Generative AI
    "gans", "generative ai", "stable diffusion", "diffusion models",
    "vae",
    # Traditional ML
    "scikit-learn", "sklearn", "xgboost", "lightgbm", "catboost",
    "random forest", "gradient boosting",
    # Data Science adjacent
    "statistical modeling", "feature engineering",
    # Specialised
    "reinforcement learning", "rl", "multi-modal", "multimodal",
    "recommendation systems", "time series",
    "bentoml", "triton", "onnx",
}

# Bonus skills from JD (cloud, infra, data)
BONUS_SKILLS: Set[str] = {
    "aws", "gcp", "azure", "cloud",
    "docker", "kubernetes", "k8s",
    "fastapi", "flask", "django",
    "apache spark", "spark", "pyspark", "kafka", "airflow",
    "sql", "postgresql", "mysql", "nosql", "mongodb",
    "python", "scala", "java",
    "git", "github", "gitlab",
    "redis", "elasticsearch",
    "react", "node.js", "typescript", "javascript",
    "apache beam", "databricks",
    "apache flink",
    "weights & biases",  # also bonus
}

# Job titles that are HIGHLY relevant
RELEVANT_TITLES: Set[str] = {
    "ai engineer", "ml engineer", "machine learning engineer",
    "data scientist", "nlp engineer", "computer vision engineer",
    "deep learning engineer", "research engineer", "research scientist",
    "senior machine learning engineer", "junior ml engineer",
    "ai researcher", "applied scientist",
    "data engineer",  # partial credit
    "software engineer",  # partial credit
    "backend engineer",  # partial credit
    "full stack engineer",  # partial credit
}

# Minimum experience for the role (years)
JD_MIN_EXPERIENCE = 3.0
JD_MAX_EXPERIENCE = 10.0

# Preferred company sizes (larger = typically better infra exposure)
PREFERRED_COMPANY_SIZES = {"1001-5000", "5001-10000", "10001+"}
GOOD_COMPANY_SIZES = {"201-500", "501-1000"}

# Preferred industries
PREFERRED_INDUSTRIES = {
    "technology", "software", "ai", "machine learning", "data",
    "it services", "saas", "fintech", "edtech", "healthtech",
    "information technology", "it", "product",
    "internet", "e-commerce",
}


@dataclass
class JobDescription:
    text: str = JD_TEXT
    core_skills: Set[str] = field(default_factory=lambda: AI_CORE_SKILLS)
    bonus_skills: Set[str] = field(default_factory=lambda: BONUS_SKILLS)
    relevant_titles: Set[str] = field(default_factory=lambda: RELEVANT_TITLES)
    min_experience: float = JD_MIN_EXPERIENCE
    max_experience: float = JD_MAX_EXPERIENCE
    preferred_company_sizes: Set[str] = field(default_factory=lambda: PREFERRED_COMPANY_SIZES)
    preferred_industries: Set[str] = field(default_factory=lambda: PREFERRED_INDUSTRIES)
