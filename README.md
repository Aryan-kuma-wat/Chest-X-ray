# Chest X-ray analysis demo

A web app that scores a chest X-ray for common findings and drafts a PDF report.

**This is a learning project, not a medical device.** It hasn't been tested on patients or reviewed by clinicians. Don't use it for medical decisions, and don't upload real patient data.

## What it does

1. Checks that the upload is a readable image, and warns if it doesn't look like an X-ray.
2. Scores it with DenseNet121, using the pretrained `densenet121-res224-all` weights from [TorchXRayVision](https://github.com/mlmed/torchxrayvision).
3. Writes a short summary with fixed templates, or with Gemini if you add an API key.
4. Creates a PDF report with a disclaimer.

I built the app around the model: the API, image checks, report and interface. I didn't train the model, and I haven't measured its accuracy in this app.

## Run it

```bash
git clone https://github.com/Aryan-kuma-wat/Chest-X-ray.git
cd Chest-X-ray
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://localhost:8000. The first start downloads the model weights.

Or use Docker:

```bash
docker build -t chest-xray .
docker run -p 8000:8000 chest-xray
```

## Gemini summaries (optional)

Put `GEMINI_API_KEY=your_key` in a `.env` file. The app then sends the model's findings, age, gender and symptoms to Google. It doesn't send the name or the image, but anything typed in the symptoms box is included.

If Gemini fails or takes over five seconds, the app uses the fixed templates.

## Known limits

- The 0.4 and 0.6 score cut-offs haven't been checked against real cases. The scores aren't the chance of having a disease.
- A low score doesn't mean a healthy X-ray, even when the summary says nothing was found.
- `llm.py` asks for `gemini-pro`, an old model name. If Google rejects it, you'll always see the template text.
- The API has no login and accepts requests from any website, so run it only on your own computer.

## Tests

```bash
pip install pytest
pytest
```

The test checks that the patient's name is never sent to Gemini.
