# Local retrieval baseline — 2026-12-02

Command: `python benchmarks/measure_retrieval.py`

Environment: Windows, Python 3.13.7, CPU inference (`torch.cuda.is_available() == False`), cached `sentence-transformers/all-MiniLM-L6-v2` revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, offline mode. Corpus: six synthetic documents. Evaluation: four synthetic questions, one expected document per question.

| Retriever | Recall@1 | Mean query time after model load |
| --- | ---: | ---: |
| Lexical | 4/4 | 0.10 ms |
| Semantic | 4/4 | 71.28 ms |

The model load time is excluded from the latency values. The corpus and question set are far too small to estimate enterprise retrieval quality or latency. This run did not generate answers, assess groundedness, or test an external data egress monitor.
