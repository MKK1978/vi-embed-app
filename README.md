# Visual Investigator Demo Builder

A Streamlit chat to embed in SAS Visual Investigator (VI). It opens on the chat. A second page,
`/embed_test`, tests the embedding. Colours and layout are in `assistant/look.py`.

## The chat

- A new chat has two steps. Tab 1: VI server address, user ID and password. Tab 2: Gemini model and API key
  (get one at https://aistudio.google.com/apikey). Each is tested, then "Begin chat" becomes available.
- Inside VI the server address is filled in from the page the app is embedded in. Check it before signing in.
- These details stay in memory for that chat only. "New chat", refreshing or closing the page clears them.
- "Save without testing" keeps the details for the tools without calling the server. The light is then amber.
- Light: green = signed in and VI answered, red = connection lost, grey = not connected. It checks again
  every two minutes.
- Optional: to give everyone one shared key, copy `.streamlit/secrets.toml.example` to
  `.streamlit/secrets.toml` and fill it in. On Streamlit Cloud paste the lines into App settings > Secrets.
  Anyone who can open the app can then use that key.
- Questions and tool results go to Google Gemini. The sign-in details do not. On the free tier Google may use
  that content to improve its products, so use only made-up data, or a paid-tier key.
- The model drop-down also accepts typed names. Its list is `MODELS` in `tools/chat.py`.
- Password sign-in may be switched off if your site uses single sign-on or multi-factor sign-in.

## 1. Test on your laptop

Double-click `run.bat` (or `uv sync`, then `uv run streamlit run streamlit_app.py`).
With the app running, open `local_embed_test.html`. It shows the app in a frame, as VI will.

## 2. Put it on Streamlit Cloud

1. Push this folder to GitHub, including `uv.lock`. Do not add `requirements.txt`.
2. On share.streamlit.io, create an app with main file `streamlit_app.py` and Python 3.12.
3. In the app's Sharing settings, make it public. Private apps cannot be embedded.

Public means anyone with the link can open it. For real data, get approval from SAS IT first:
passwords typed into the chat pass through Streamlit's servers.

## 3. Embed it in VI

1. Ask your Viya administrator to allow the app's address in the `frame-src` part of the content
   security policy that VI uses, in SAS Environment Manager. Keep the existing values and add only
   `https://YOUR-APP.streamlit.app`.
2. Sign out of VI and back in.
3. On a VI page, add an iFrame control with this address:
   `https://YOUR-APP.streamlit.app/embed_test?embed=true` for the test page, or
   `https://YOUR-APP.streamlit.app/?embed=true` for the chat.
4. To test passing a value, add `&record_id=123` to the end.

## 4. What you should see

| Result in VI | Meaning |
|---|---|
| All three checks work | Embedding works. Start adding tools |
| Blank frame or "refused to connect" | Press F12 and open Console. A `frame-src` error means step 3.1 is not done |
| Streamlit sign-in page or endless redirect | The app is not public, or `?embed=true` is missing |
| Page shows but the button does nothing | The network is probably blocking WebSockets (`wss://`) to streamlit.app |

## Add a tool later

- **Something the chat can do:** add a function in `assistant/vi_tools.py`. The file explains how.
- **A new page:** create `tools/my_page.py`, then add one line to `PAGES` in `streamlit_app.py`.
