#!/bin/bash

# Start the Persona Extraction API using the existing venv
echo "🎯 Starting Persona Extraction API..."
echo "Using existing virtual environment: ../../venv"

# Activate the virtual environment and start the server
source ../../venv/bin/activate && python persona_api.py