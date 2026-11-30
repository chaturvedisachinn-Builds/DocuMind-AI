
"""Ground-truth evaluation dataset for DocuMind AI.

Expected chunk IDs were verified against the current SQLite database.
"""

JD_ID = "99b5947a-802f-4790-8c5d-48373a399e2d"
DEFINITIONS_ID = "7ae66423-4b0e-4800-8a8d-46db050a39da"

JD_OVERVIEW = "3cc22655-f759-4a02-9164-e7c6bec5ea6d"
JD_INTRO = "038a50c5-8eb4-4893-b61c-afd1df020e4d"
JD_RESPONSIBILITIES = "25eeb867-017f-4a77-a56a-22ccf76a4ff2"
JD_SALARY_SHIFTS = "4bf162ab-6972-482e-a2f3-08672d1d0ea7"
JD_ELIGIBILITY = "f2d6dda5-5d67-4ae8-9bb1-ec91295445d4"

DEF_BASIC = "32573d86-37a2-407c-bd30-3b5072c3e7cc"
DEF_ADVANCED = "0473edd6-a2fc-4254-9c60-d2a76b75fe2d"


EVALUATION_DATASET = [
    {
        "id": "JD-01",
        "document_id": JD_ID,
        "question": "What are the main responsibilities of the Customer Success Associate?",
        "answerable": True,
        "relevant_chunk_ids": [JD_RESPONSIBILITIES],
        "reference_answer": "Learn Recruit CRM, handle client queries, understand customer needs, solve user challenges, follow communication guidelines, build client relationships, and deliver exceptional service.",
        "category": "responsibilities",
    },
    {
        "id": "JD-02",
        "document_id": JD_ID,
        "question": "How long is the traineeship and what is its monthly payment?",
        "answerable": True,
        "relevant_chunk_ids": [JD_RESPONSIBILITIES],
        "reference_answer": "The traineeship lasts 6 months and pays INR 20,000 per month.",
        "category": "numerical",
    },
    {
        "id": "JD-03",
        "document_id": JD_ID,
        "question": "What is the CTC offered for the full-time Customer Success Associate position?",
        "answerable": True,
        "relevant_chunk_ids": [JD_SALARY_SHIFTS],
        "reference_answer": "The full-time position offers INR 8,00,000 CTC, comprising INR 6,00,000 base salary and INR 2,00,000 yearly performance pay.",
        "category": "numerical",
    },
    {
        "id": "JD-04",
        "document_id": JD_ID,
        "question": "Who is eligible to apply for this opportunity?",
        "answerable": True,
        "relevant_chunk_ids": [JD_ELIGIBILITY],
        "reference_answer": "Freshers completing graduation or post-graduation in 2027, irrespective of specialization.",
        "category": "eligibility",
    },
    {
        "id": "JD-05",
        "document_id": JD_ID,
        "question": "What are the available work shifts?",
        "answerable": True,
        "relevant_chunk_ids": [JD_SALARY_SHIFTS, JD_ELIGIBILITY],
        "reference_answer": "Europe, Asia Pacific, Half North America, Full North America, and Middle East shifts.",
        "category": "multi_chunk",
    },
    {
        "id": "JD-06",
        "document_id": JD_ID,
        "question": "How many positions are available?",
        "answerable": True,
        "relevant_chunk_ids": [JD_RESPONSIBILITIES],
        "reference_answer": "There are 10 positions.",
        "category": "numerical",
    },
    {
        "id": "JD-07",
        "document_id": JD_ID,
        "question": "What benefits does Recruit CRM mention for employees?",
        "answerable": True,
        "relevant_chunk_ids": [JD_OVERVIEW],
        "reference_answer": "Fully remote work, sponsored L&D programs, company-paid team outbounds, competitive pay, full insurance coverage, and an ARR-linked performance bonus subject to conditions.",
        "category": "benefits",
    },
    {
        "id": "JD-08",
        "document_id": JD_ID,
        "question": "How many recruitment firms does Recruit CRM serve and across how many countries?",
        "answerable": True,
        "relevant_chunk_ids": [JD_OVERVIEW],
        "reference_answer": "Over 2,000 recruitment firms across more than 100 countries.",
        "category": "numerical",
    },
    {
        "id": "JD-09",
        "document_id": JD_ID,
        "question": "What stages are included in the selection process?",
        "answerable": True,
        "relevant_chunk_ids": [JD_ELIGIBILITY],
        "reference_answer": "An online MCQ test, an assignment, and virtual interviews.",
        "category": "selection",
    },
    {
        "id": "JD-10",
        "document_id": JD_ID,
        "question": "What is the company's annual recurring revenue mentioned in the overview?",
        "answerable": True,
        "relevant_chunk_ids": [JD_OVERVIEW],
        "reference_answer": "Over 11 million dollars in Annual Recurring Revenue.",
        "category": "numerical",
    },
    {
        "id": "JD-11",
        "document_id": JD_ID,
        "question": "What is the company's annual growth rate and profit margin?",
        "answerable": True,
        "relevant_chunk_ids": [JD_OVERVIEW],
        "reference_answer": "Over 40% year-over-year growth and a 30% annual profit margin.",
        "category": "numerical",
    },
    {
        "id": "DEF-01",
        "document_id": DEFINITIONS_ID,
        "question": "What is a Base Station?",
        "answerable": True,
        "relevant_chunk_ids": [DEF_BASIC],
        "reference_answer": "A fixed or non-moving station used for radio communication with mobile stations.",
        "category": "definition",
    },
    {
        "id": "DEF-02",
        "document_id": DEFINITIONS_ID,
        "question": "What is the difference between forward and reverse control channels?",
        "answerable": True,
        "relevant_chunk_ids": [DEF_BASIC],
        "reference_answer": "The forward control channel transmits information from the base station to the mobile station. The reverse control channel transmits information from the mobile station to the base station.",
        "category": "comparison",
    },
    {
        "id": "DEF-03",
        "document_id": DEFINITIONS_ID,
        "question": "What is a Mobile Switching Center and what does it do?",
        "answerable": True,
        "relevant_chunk_ids": [DEF_ADVANCED],
        "reference_answer": "The Mobile Switching Center coordinates the routing of calls and is also called the Mobile Telephone Switching Office.",
        "category": "definition",
    },
    {
        "id": "DEF-04",
        "document_id": DEFINITIONS_ID,
        "question": "Explain the process of Hand Off in mobile communication.",
        "answerable": True,
        "relevant_chunk_ids": [DEF_ADVANCED],
        "reference_answer": "Hand Off is the process of transferring a mobile station from one base station to another while the mobile station is moving.",
        "category": "definition",
    },
    {
        "id": "DEF-05",
        "document_id": DEFINITIONS_ID,
        "question": "What is a Pager according to the document?",
        "answerable": True,
        "relevant_chunk_ids": [DEF_ADVANCED],
        "reference_answer": "A brief message broadcast over the service area by multiple base stations simultaneously, called simulcasting.",
        "category": "definition",
    },
    {
        "id": "UNANS-01",
        "document_id": JD_ID,
        "question": "Who is the CEO of Recruit CRM?",
        "answerable": False,
        "relevant_chunk_ids": [],
        "reference_answer": None,
        "category": "unanswerable",
    },
    {
        "id": "UNANS-02",
        "document_id": JD_ID,
        "question": "What is the exact application deadline?",
        "answerable": False,
        "relevant_chunk_ids": [],
        "reference_answer": None,
        "category": "unanswerable",
    },
    {
        "id": "UNANS-03",
        "document_id": DEFINITIONS_ID,
        "question": "What frequency band is used by the Mobile Switching Center?",
        "answerable": False,
        "relevant_chunk_ids": [],
        "reference_answer": None,
        "category": "unanswerable",
    },
    {
        "id": "UNANS-04",
        "document_id": JD_ID,
        "question": "What is the exact street address of Recruit CRM's Ahmedabad office?",
        "answerable": False,
        "relevant_chunk_ids": [],
        "reference_answer": None,
        "category": "unanswerable",
    },
]
