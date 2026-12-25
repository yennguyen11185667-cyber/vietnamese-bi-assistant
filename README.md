# Vietnamese BI assistant that knows when not to answer

**Problem:** a tool that turns questions into SQL is most dangerous when it returns a number that looks right but is not.

This assistant answers business questions typed in Vietnamese, with or without accents. It shows the number, the definition and the SQL. **If any word of the question is not understood, it says so instead of guessing.**

**Live demo:** https://yennguyen11185667-cyber.github.io/vietnamese-bi-assistant/ (runs fully in the browser: no server, no API key)

![Demo](images/demo.png)

## Results

40 test questions were written before the engine, each with a hand-written SQL answer or a "must decline" label.

| | First run | After fixing general bugs |
|---|---|---|
| Correct | **35 / 40** | 39 / 40 |
| **Wrong number returned** | **0** | **0** |
| Answered when it should decline | 0 | 0 |
| Declined although it could answer | 5 | 1 |

The first run is the fair score, because the fixes were made after seeing its errors. Details: [`results/`](results).

## How it works

```
question -> remove accents -> match metrics, dimensions, values, time -> anything left over? decline
                                      |                                      
                              semantic.yaml (definitions)  ->  SQL built from the model  ->  read-only database
```

- **[`semantic.yaml`](semantic.yaml) is the single source of truth.** It defines 13 metrics, what each can be split by, and the terms that must not be guessed. For example, "lợi nhuận" alone is declined, because only gross profit can be calculated.
- **User text never reaches the SQL.** Queries are built only from the semantic model.
- **Rules, not an LLM.** Results are repeatable, free and easy to audit. The cost is less flexible language.

A bug worth knowing: without accents, "các kênh" (the channels) looks like the metric "CAC". The engine checks accents and capitals first, and [a test](tests/test_engine.py) guards it.

## Try it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/ask.py "Tỷ lệ hủy theo phương thức thanh toán quý 4"
python eval/evaluate.py test
python -m pytest tests
python src/build_demo.py && python -m http.server -d docs   # then open localhost:8000
```

## Limitations

- The test set is small and was written by the author of the engine. Questions from real users would be harder.
- It does not support exclusions ("except..."), thresholds ("over 5 million"), weeks or days. It declines these.
- The shop data is **synthetic**. It does not describe a real company.
- Next step: let an LLM rephrase declined questions, while the same model still builds the SQL.
