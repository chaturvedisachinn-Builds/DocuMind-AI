EXPERIMENT_ID = "d5fac4ed-5531-42f6-bcc9-0b92399b3c89"

EXP_P1 = "9e85d367-0d41-47a8-aa11-6307e13b4bb8"
EXP_P2 = "4b363d8c-bf87-4c40-8910-814e84907806"
EXP_P3 = "0139f0a1-5f53-41a5-9a78-63b972b7f927"

EVALUATION_DATASET = [
    {
        "id": "EXP-01",
        "document_id": EXPERIMENT_ID,
        "question": "What diffraction parameter values are initialized in Experiment 4?",
        "answerable": True,
        "relevant_chunk_ids": [EXP_P1],
        "reference_answer": "The initialized values are -2, -1, 0, 1, 2, 3, 4 and 5.",
        "category": "numerical",
    },
    {
        "id": "EXP-02",
        "document_id": EXPERIMENT_ID,
        "question": "What is the diffraction gain when the parameter v equals 3?",
        "answerable": True,
        "relevant_chunk_ids": [EXP_P2],
        "reference_answer": "-22.499 dB.",
        "category": "table_lookup",
    },
    {
        "id": "EXP-03",
        "document_id": EXPERIMENT_ID,
        "question": "What is the diffraction gain when v equals 0?",
        "answerable": True,
        "relevant_chunk_ids": [EXP_P2],
        "reference_answer": "-6.0206 dB.",
        "category": "table_lookup",
    },
    {
        "id": "EXP-04",
        "document_id": EXPERIMENT_ID,
        "question": "Which equation condition is used when the diffraction parameter is greater than 2.4?",
        "answerable": True,
        "relevant_chunk_ids": [EXP_P1, EXP_P3],
        "reference_answer": "For v greater than 2.4, the program uses 20*log10(0.225/v).",
        "category": "technical",
    },
    {
        "id": "UNANS-01",
        "document_id": EXPERIMENT_ID,
        "question": "What is the exact physical distance between the transmitter and receiver in Experiment 4?",
        "answerable": False,
        "relevant_chunk_ids": [],
        "reference_answer": None,
        "category": "unanswerable",
    },
]
