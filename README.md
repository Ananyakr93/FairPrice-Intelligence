# FairPrice Intelligence

A Streamlit dashboard for comparing pricing explanations, evaluating break-even scenarios, and planning experiments.

## Run locally

Use Python 3.11. From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [the local dashboard](http://localhost:8501). The bundled CSV contains independently generated synthetic responses for demonstration.

## Manual acceptance checks

1. Decision opens with the survey sample already analysed. Open Edit scenario, select Advanced weighting and sample presets, Student-heavy, then Analyse. Visit the eight views through the four navigation sections. Switch to Survey sample as is for an unweighted comparison.
3. Save scenario A. Change wording. Confirm the stale-input notice, press Analyse, save scenario B and compare.
4. In Edit scenario, select the quick-commerce high-demand demo and click Run demo. Verify the 12% increase yields 89.3% revenue break-even retention. Switch to Business planning for sensitivity analysis. Try uploading an invalid CSV and confirm the previous dataset stays available.
5. Enter 1,000 monthly orders, Rs 400 order value and 20 percent margin. Press Analyse. Business Impact should show 40 percent profit break-even and about 76.9 percent revenue break-even.
6. Edit the Test Planner baseline to 0.40 and minimum detectable change to 0.05. At alpha 0.05 and power 0.80 the result should be 1,534 per arm. Download and read the Markdown brief.
7. Open Evidence and Method, Downloads. Download and open the PDF and confirm the selected platform, wording, sample and verdict. Download cleaned data and thresholds.
8. Reset and confirm the default survey scenario returns. Press Ctrl+C in the launch terminal to stop the server.



Custom scenarios support currency and reporting-period selections, fixed unit cost or constant gross margin, A/B comparison exports and planning PDFs. Business planning accepts observed control and treatment results. Export the experiment CSV before closing the session. Currency selection labels inputs and outputs in the same currency.

The Decision workspace also includes an Explanation Recommender. It creates five editable explanation drafts tailored to the selected platform, price increase, customer profile, stated reason, and business goal. These are local templates, not LLM-generated predictions. Generated wording is explicitly marked unmeasured; use the test planner and a randomized customer experiment to learn which message improves actual order completion. The bundled synthetic survey is not used to assign scores to newly generated text.

The Decision workspace includes FairPrice AI Copilot for natural-language pricing questions. It connects to Groq's free-tier API when `GROQ_API_KEY` is set. Create a key in the [Groq Console](https://console.groq.com/keys), then set it in the environment before starting Streamlit. The default model is `openai/gpt-oss-20b`; optionally override it with `FAIRPRICE_LLM_MODEL`. Groq has free-tier rate limits, which can change. Alternatively, set `FAIRPRICE_LLM_API_KEY` and `FAIRPRICE_LLM_BASE_URL` for another OpenAI-compatible provider. When enabled, the question and aggregate scenario/evidence context are sent to that provider; respondent-level rows are not sent. Without a key, Copilot uses a local dashboard-grounded response.
