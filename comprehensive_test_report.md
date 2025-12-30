# Comprehensive Model Stress Test Report

## Summary Statistics

| Model | Category | Pass Rate | Avg Qual |
|-------|----------|-----------|----------|
| Groq_LLaMA_3.1_8B | Logic & Math | 67% (2/3) | 7.3 |
| Groq_LLaMA_3.1_8B | Coding & Tech | 100% (3/3) | 9.7 |
| Groq_LLaMA_3.1_8B | Creative & Writing | 100% (3/3) | 8.0 |
| Groq_LLaMA_3.1_8B | Data Extraction | 50% (1/2) | 4.5 |
| Groq_Moonshot_K2 | Logic & Math | 100% (3/3) | 9.3 |
| Groq_Moonshot_K2 | Coding & Tech | 100% (3/3) | 9.7 |
| Groq_Moonshot_K2 | Creative & Writing | 100% (3/3) | 9.0 |
| Groq_Moonshot_K2 | Data Extraction | 50% (1/2) | 6.0 |

## Detailed Failures (Needs Attention)

- **Groq_LLaMA_3.1_8B** [Logic & Math]: If I have a 3 gallon jug and a 5 gallon jug, how c... (Score: 2/4)
- **Groq_LLaMA_3.1_8B** [Data Extraction]: Extract the name, date, and location from: 'Join u... (Score: 0/7)
- **Groq_Moonshot_K2** [Data Extraction]: Extract the name, date, and location from: 'Join u... (Score: 3/4)
