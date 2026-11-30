# AnimationStudio AI — upgraded version

A Streamlit application that creates a five-scene animated explainer video.

## Features
- Cohere generates a structured five-scene storyboard.
- Pollinations generates a separate illustration for each scene.
- Pillow adds scene captions and gentle camera movement.
- gTTS creates English or Hindi narration.
- A small original synthesized music bed can be mixed under narration.
- FFmpeg combines the visuals and audio into an MP4.

## Important API setup
This version uses two separate services:
1. Cohere for the storyboard.
2. Pollinations for AI image generation.

Create a server-side **secret key** at https://enter.pollinations.ai/keys. Check its budget and image permissions. Image generation can incur usage charges. Keep the key private and do not commit `.env` to GitHub.

## Windows setup
1. Extract the ZIP.
2. Open the extracted `AnimationStudioAI_Upgrade` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   `python -m venv venv`
5. Activate it:
   `venv\Scripts\activate`
6. Install packages:
   `pip install -r requirements.txt`
7. Rename `.env.example` to `.env`.
8. Put your existing Cohere key and your Pollinations secret key into `.env`.
9. Run:
   `streamlit run streamlit_app.py`

## Notes
- The app uses five generated still illustrations with camera movement and fades; it is not a full text-to-video diffusion model.
- Narration uses gTTS and therefore requires an internet connection.
- The music is synthesized by the app and is not a downloaded commercial song.
- If generation fails, expand **Technical error details** and inspect the terminal.
- For deployment, add both environment variables in your hosting provider's secret/environment-variable settings. Never upload `.env`.


## Deploy to Render
1. Push this project folder to a GitHub repository. Do not commit `.env`.
2. In Render, choose **New +** → **Blueprint** and connect the repository containing `render.yaml`, or create a Web Service manually.
3. For a manual Web Service, use: Build command `pip install -r requirements.txt`; Start command `streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true`.
4. Add environment variables `COHERE_API_KEY` and `POLLINATIONS_API_KEY` in Render. Use the values from your local `.env`.
5. Deploy and open the generated `onrender.com` URL.

Note: video rendering and image generation use memory and external API usage. A free hosting instance may run out of memory for longer or repeated renders; if this happens, reduce duration or use a larger instance.
