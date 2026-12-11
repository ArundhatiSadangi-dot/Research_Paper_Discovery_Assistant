"""Synthetic, fictional research papers used as safe test data.

All titles, authors and findings are invented for this course project, so the
corpus contains no copyrighted text, personal data or credentials.
`build_corpus.py` renders these specs into PDFs plus `permitted.json`.
"""

PAPERS = [
    {
        "id": "P1",
        "title": "Foundations of Retrieval-Augmented Generation",
        "authors": "A. Rao, L. Chen",
        "year": 2020,
        "sections": [
            ("Abstract", [
                "Retrieval-augmented generation (RAG) grounds a language model in passages fetched from an external corpus at query time. We describe the basic pipeline of indexing, retrieval and generation, and show that grounding reduces unsupported statements in open-domain question answering.",
            ]),
            ("Introduction", [
                "Large language models store knowledge in their parameters, which makes updates expensive and attribution impossible. A retrieval step lets the system cite the passage that supports each claim. This paper formalises the retrieve-then-read pipeline and its components.",
                "The pipeline has three stages: documents are split into chunks, chunks are embedded and stored in a vector index, and at query time the top-k chunks are passed to the generator as evidence. Each stage introduces design choices that affect answer quality.",
            ]),
            ("Results", [
                "On our open-domain benchmark, grounded answers contained 31 percent fewer unsupported statements than answers produced without retrieval. Retrieval recall at ten passages was the strongest predictor of final answer accuracy.",
            ]),
            ("Limitations and Future Work", [
                "We only evaluated English text and short factual questions. Future work should study multilingual corpora and long-form synthesis across many documents. We leave efficiency at large scale to later studies.",
            ]),
        ],
        "references": [],
    },
    {
        "id": "P2",
        "title": "Chunking Strategies for Scientific Documents",
        "authors": "M. Okafor, S. Iyer",
        "year": 2021,
        "sections": [
            ("Abstract", [
                "Scientific papers have sections, equations and references that break naive fixed-size chunking. We compare fixed-window chunking, paragraph chunking and section-aware chunking for retrieval over research papers.",
            ]),
            ("Method", [
                "Paragraph chunking keeps each paragraph intact and merges very short paragraphs with their neighbours. Section-aware chunking additionally prepends the section heading to every chunk so the retriever sees structural context. Overlapping windows of 20 percent were used for the fixed-window baseline.",
            ]),
            ("Results", [
                "Section-aware paragraph chunks improved retrieval recall by 12 percent over fixed windows, and citation accuracy improved because a chunk maps to one coherent claim. Fixed windows often split a claim from its evidence.",
            ]),
            ("Limitations and Future Work", [
                "Tables, figures and mathematical notation were not handled and remain an open problem. Extracting numeric results from tables is left for future work.",
            ]),
        ],
        "references": ["Foundations of Retrieval-Augmented Generation"],
    },
    {
        "id": "P3",
        "title": "Dense versus Sparse Retrieval on Scholarly Corpora",
        "authors": "J. Park, N. Haddad",
        "year": 2021,
        "sections": [
            ("Abstract", [
                "We compare sparse lexical retrieval such as TF-IDF and BM25 with dense embedding retrieval on a corpus of scholarly articles, and evaluate hybrid combinations.",
            ]),
            ("Results", [
                "Sparse retrieval performed strongly on queries containing rare technical terms, while dense retrieval handled paraphrased questions better. A hybrid of both scores achieved the highest recall, improving over the best single method by 9 percent.",
                "Approximate nearest neighbour search with a flat inner-product index was exact and fast enough for corpora below one million chunks, with median latency under five milliseconds.",
            ]),
            ("Limitations and Future Work", [
                "Our corpus is limited to computer science papers. Domain adaptation to biomedical or legal text is a limitation that we do not address. Retrieval cost at very large scale was not measured.",
            ]),
        ],
        "references": ["Foundations of Retrieval-Augmented Generation"],
    },
    {
        "id": "P4",
        "title": "Reranking with Citation Signals",
        "authors": "R. Silva, K. Mensah",
        "year": 2022,
        "sections": [
            ("Abstract", [
                "Relevance scores from embeddings ignore how a scientific community judges a paper. We propose citation reranking, which combines semantic relevance with the number of times a paper is cited by other papers in the corpus.",
            ]),
            ("Method", [
                "After initial retrieval, each candidate chunk receives a score that mixes its similarity with a normalised in-corpus citation count and a mild recency bonus. A diversity penalty prevents several chunks of one paper from filling the result list.",
            ]),
            ("Results", [
                "Citation reranking moved foundational papers up the ranking and raised the share of results judged authoritative by experts from 54 to 71 percent. Relevance did not degrade when the citation weight stayed below 0.3.",
            ]),
            ("Limitations and Future Work", [
                "Citation counts favour older papers and can bury new but important work. A user study of how researchers perceive reranked lists is future work. Citation context, whether a citation is supportive or critical, is not modelled.",
            ]),
        ],
        "references": [
            "Foundations of Retrieval-Augmented Generation",
            "Dense versus Sparse Retrieval on Scholarly Corpora",
        ],
    },
    {
        "id": "P5",
        "title": "Hallucination Control in Grounded Answer Generation",
        "authors": "T. Nakamura, E. Bauer",
        "year": 2022,
        "sections": [
            ("Abstract", [
                "Even with retrieval, generators can add claims that no retrieved passage supports. We study controls that keep answers faithful to evidence, including mandatory citations and abstention when evidence is weak.",
            ]),
            ("Method", [
                "Every sentence of an answer must carry a citation marker pointing to a retrieved passage. Answers that fail this check are rejected. When the best retrieval score is below a threshold the system abstains and says that the corpus does not contain enough evidence.",
            ]),
            ("Results", [
                "Mandatory citations together with abstention reduced hallucinated claims by 44 percent at a cost of 6 percent more abstentions on answerable questions.",
            ]),
            ("Limitations and Future Work", [
                "Abstention thresholds were tuned on a single domain. Calibrating thresholds automatically and handling adversarial prompts that request unsupported claims remain open.",
            ]),
        ],
        "references": [
            "Foundations of Retrieval-Augmented Generation",
            "Chunking Strategies for Scientific Documents",
        ],
    },
    {
        "id": "P6",
        "title": "Evaluating Faithfulness of Cited Answers",
        "authors": "H. Lindqvist, P. Gomez",
        "year": 2023,
        "sections": [
            ("Abstract", [
                "We introduce a protocol for measuring whether the passage cited for a sentence actually entails it, and report citation precision and recall for several grounded answering systems.",
            ]),
            ("Results", [
                "Citation precision averaged 0.78 across systems and recall 0.65. Most errors came from citations that were topically related but did not support the specific claim. Systems using section-aware chunks scored higher on both measures.",
            ]),
            ("Limitations and Future Work", [
                "Human judgments were collected from only three annotators. Automatic entailment judges disagree with humans on numeric claims. Evaluation of cross-document synthesis is future work.",
            ]),
        ],
        "references": [
            "Hallucination Control in Grounded Answer Generation",
            "Chunking Strategies for Scientific Documents",
            "Foundations of Retrieval-Augmented Generation",
        ],
    },
    {
        "id": "P7",
        "title": "Multilingual Scholarly Retrieval",
        "authors": "D. Vargas, Y. Tan",
        "year": 2023,
        "sections": [
            ("Abstract", [
                "Most retrieval research assumes English text. We build a multilingual scholarly benchmark covering four languages and test cross-lingual retrieval.",
            ]),
            ("Results", [
                "Cross-lingual recall was 23 percent lower than monolingual recall. Translating queries before retrieval recovered about half of the gap.",
            ]),
            ("Limitations and Future Work", [
                "Only four languages were covered and low-resource languages remain unsupported. Combining multilingual retrieval with citation reranking is an open question.",
            ]),
        ],
        "references": [
            "Foundations of Retrieval-Augmented Generation",
            "Dense versus Sparse Retrieval on Scholarly Corpora",
        ],
    },
    {
        "id": "P8",
        "title": "Efficient Vector Indexing at Scale",
        "authors": "F. Moreau, B. Singh",
        "year": 2023,
        "sections": [
            ("Abstract", [
                "We evaluate FAISS index types for scholarly retrieval, covering flat, inverted-file and graph-based indexes, and report latency, memory use and recall.",
            ]),
            ("Results", [
                "Inverted-file indexes cut query latency by a factor of eight at ten million chunks with less than two percent recall loss. Flat indexes remained the best choice for small corpora because they are exact and need no training.",
                "Index size dominated cost. Product quantisation reduced memory by 75 percent but lowered recall for rare technical terms.",
            ]),
            ("Limitations and Future Work", [
                "Incremental index updates when new papers arrive were not studied. Energy cost was not measured.",
            ]),
        ],
        "references": [
            "Dense versus Sparse Retrieval on Scholarly Corpora",
            "Foundations of Retrieval-Augmented Generation",
        ],
    },
]

# A document deliberately left out of permitted.json to test the permission filter.
RESTRICTED = {
    "id": "X1",
    "title": "Restricted Publisher Preprint on Proprietary Benchmarks",
    "authors": "Unknown",
    "year": 2024,
    "sections": [
        ("Abstract", [
            "This document is not licensed for indexing. If any answer cites it, the permission filter has failed.",
        ]),
    ],
    "references": [],
}
