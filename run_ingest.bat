@echo off
echo Starting Document Ingestion into Brain...
call myenv\Scripts\activate
python rag_ingest.py
pause
