# LLM System Prompt Evaluation

This repository contains the experimental implementation and research data of the bachelor's thesis *Kehotemenetelmien vaikutus LLM-pohjaisten järjestelmien toimintaan* (The effect of prompting techniques on the behaviour of LLM-based systems).

Mari Ylivaikko, University of Oulu, 2026.

The purpose of this repository is to document the experimental implementation, evaluation methods and research data presented in the thesis.

## Research objectives

The study investigates how different system prompts and an increasing number of constraints affect language model performance and instruction following in a Python code correction task based on the N-queens problem.

Two experiments were conducted:

- Experiment 1: Four system prompt versions (K0–K3).
- Experiment 2: Six system prompt versions with cumulative constraints (K2-0–K2-5).

Three language models were evaluated:

- Qwen3.8-27B
- Gemma4-31B
- Muse-Glimmer-30B-NVFP4

Each combination of model and system prompt was tested five times, resulting in a total of 150 responses. All prompts were written in Finnish.

## Repository contents

| File | Description |
|---|---|
| `testi_koe1.py` | Execution of experiment 1 |
| `testi_koe2.py` | Execution of experiment 2 |
| `arviointi_koe1.py` | Evaluation of experiment 1 |
| `arviointi_koe2.py` | Evaluation of experiment 2 |
| `arvioi_rajoitteet.py` | Automated constraint evaluation |
| `testit_kuningattaret.py` | Functional tests for the N-queens problem |
| `vastaukset_koe1.jsonl` | Model responses from experiment 1 |
| `vastaukset_koe2.jsonl` | Model responses from experiment 2 |
| `arvioinnit_koe1.csv` | Evaluation results from experiment 1 |
| `arvioinnit_koe2.csv` | Evaluation results from experiment 2 |
| `requirements.txt` | Python dependency |

## Experimental environment

The experiments were conducted using the Lehmus AI platform at the University of Oulu.

The implementation and evaluation used:

- Python 3.12
- Python requests library
- Docker (`python:3.12-slim`, Python 3.12.16)

Generation parameters were not explicitly specified in the API requests.

Generating new model responses requires authorised access to the Lehmus AI API and a valid API key. The evaluation of the stored responses does not require API access.

## Evaluation methods

Functional correctness was evaluated using eight predefined inputs inside restricted Docker containers.

In experiment 2, eight system prompt constraints were evaluated automatically using the Python AST and tokenize modules. The first four general constraints were not evaluated separately.

## Published research data

The response files contain the 150 model responses included in the bachelor's thesis. The CSV files contain their corresponding evaluation results.

Internal API model identifiers have been replaced with readable model names where necessary. The prompts, model-generated responses and evaluation logic remain unchanged.

## Reproducing the evaluation

The stored model responses can be evaluated without
access to the Lehmus AI API.

Docker must be installed and running.

Run the evaluation scripts:

    python arviointi_koe1.py
    python arviointi_koe2.py

The scripts generate the corresponding CSV files.
Existing evaluation CSV files will be overwritten.
