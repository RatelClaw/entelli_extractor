#!/bin/bash

# Start the Lightning Persona Extraction API using lightning_extractor's own venv
echo "⚡ Starting Lightning Persona Extraction API..."
echo "Using lightning_extractor virtual environment: ../.venv"

# Activate the lightning_extractor virtual environment and start the server
source ../.venv/bin/activate && python lightning_persona_api.py