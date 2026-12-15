"""Connect help: a detailed, click-by-click guide for connecting YouTube or Instagram, plus a chat with the owner's
own Claude about it. The owner can type questions and attach screenshots; Claude sees them and says what to click.

Each turn is a one-shot Agent SDK query with no tools. The first turn returns a session id; the page sends it back
and the next turn resumes that session, so Claude remembers earlier messages and screenshots. Nothing is stored here.
"""
import base64
import os

GUIDES = {
    "youtube": """### Before you start
You need the Google account that owns (or manages) the YouTube channel. Everything here is free. About 10 minutes, only once: one Google key file works for all your channels.

### Part 1: make a Google Cloud project
1. Open https://console.cloud.google.com and sign in. Accept the terms if Google asks.
2. Top left, next to "Google Cloud", press the project picker, then **New project**. Name it `Neesmo`, press **Create**, wait a few seconds, then pick it in the project picker so its name shows at the top.

### Part 2: turn on the two YouTube APIs
3. In the search bar at the top, type **YouTube Data API v3**, open it and press **Enable**.
4. Search again for **YouTube Analytics API**, open it and press **Enable**.

### Part 3: the sign-in screen (Google Auth Platform)
5. Search for **Google Auth Platform** (it was called "OAuth consent screen") and press **Get started**.
6. App information: name `Neesmo`, support email = your email. Press **Next**.
7. Audience: choose **External**. Press **Next**. Contact email: your email. Press **Next**, tick the agreement, press **Continue**, then **Create**.
8. In the left menu open **Audience**. Under **Test users** press **Add users**, type the Google email that owns the channel, press **Save**.

### Part 4: make the key file
9. In the left menu open **Clients**, press **Create client**.
10. Application type: **Desktop app**. Any name. Press **Create**.
11. In the window that appears press **Download JSON**. That file is your Google key file (its name starts with `client_secret_`).

### Part 5: back in Neesmo
12. Step 1: upload that file (or press "It's already on Claude" if Claude already has it).
13. Step 2: press **Sign in with Google**. Pick the account that owns the channel. If the channel is a brand account, pick the channel itself in the list.
14. Google shows **"Google hasn't verified this app"**. That's normal: it is your own app. Press **Advanced**, then **Go to Neesmo (unsafe)**.
15. Tick every box (upload, manage, view, analytics) and press **Continue**.
16. You land on an error page ("This site can't be reached", address starts with `http://localhost:8765/`). That's normal too. Copy the **whole** address from the address bar.
17. Step 3: paste it and press **Connect**. Done.

### If something goes wrong
- **"Access blocked" / Error 403: access_denied**: your email is not a test user. Do step 8 with the exact email you sign in with.
- **Error 400: redirect_uri_mismatch**: the client is not a Desktop app. Do steps 9-11 again with type Desktop app and upload the new file.
- **"invalid_grant" or the link doesn't work**: the link is used once and expires in minutes. Do steps 13-17 again and paste right away.
- **The wrong channel got connected**: sign in again and pick the right channel in step 13.
- **Neesmo asks you to sign in again after a week**: apps in "Testing" lose the sign-in after 7 days. To stop that, open Google Auth Platform › Audience and press **Publish app** (no Google review is needed for your own use).
- **quotaExceeded**: YouTube gives each project about 6 uploads a day. It resets at midnight Pacific time.""",

    "instagram": """### Before you start
You need the Instagram account and, for Facebook Reels, a Facebook Page. Everything is free. About 15 minutes, only once.

### Part 1: get the Instagram account ready
1. In the Instagram app: your profile › menu (☰) › **Account type and tools** › **Switch to professional account**. Pick **Creator** or **Business**.
2. Only if you want Reels on Facebook too: make a Page at https://www.facebook.com/pages/create, then on the Page open **Settings › Linked accounts › Instagram** and connect your Instagram account.

### Part 2: make a Meta developer app
3. Open https://developers.facebook.com, log in with Facebook and press **Get started** to make a free developer account (verify your phone or email if asked).
4. Press **My Apps › Create app**. Name it `Neesmo`, add your email.
5. When asked for a use case, pick **Manage messaging & content on Instagram** (this is "Instagram API with Instagram Login"). If Meta instead asks for an app type, choose **Business**, then add the product **Instagram** and choose **API setup with Instagram login**. Finish with **Create app**.
6. Leave the app in **Development** mode. It can post to your own accounts without any Meta review.

### Part 3: let the app use your Instagram account
7. In the app's left menu open **App roles › Roles**. Press **Add People**, choose **Instagram Tester**, type your Instagram username, press **Add**.
8. Accept the invite: on a computer open https://www.instagram.com/accounts/manage_access/ , choose the **Tester invites** tab and press **Accept**. (In the app: Settings › Website permissions › Apps and websites › Tester invites.)

### Part 4: make the token
9. Back on developers.facebook.com, open your app › **Use cases** › the Instagram use case › **Customize** (or **API setup with Instagram login**).
10. At **Generate access tokens** press **Add account**, log in to Instagram and allow everything it asks.
11. Next to your account press **Generate token**. Tick "I understand", then copy the token. It is long and starts with `IG`.

### Part 5: back in Neesmo
12. Paste the token in the Instagram box and press **Connect**. The token lasts 60 days; Neesmo renews it by itself.

### If something goes wrong
- **"Insufficient developer role"** when adding the account: steps 7-8 are not done, or the invite is not accepted yet.
- **No "Add account" button**: you are on the wrong page. Use the page from step 9, not "Instagram API with Facebook Login".
- **Neesmo says the token is invalid**: copy it again in full (no spaces), or press Generate token again for a fresh one.
- **"The user must be a professional account"**: do step 1 first, then make a new token.
- **Posting fails with a permissions error**: in the use case, make sure `instagram_business_content_publish` is in the permissions list, then make a new token.""",
}

TITLES = {"youtube": "Connect YouTube: the detailed guide", "instagram": "Connect Instagram: the detailed guide"}
MAX_IMAGES = 4
MAX_IMAGE = 8 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}


def guide(platform: str) -> dict:
    if platform not in GUIDES:
        raise KeyError(platform)
    return {"title": TITLES[platform], "text": GUIDES[platform]}


def _system(platform: str) -> str:
    name = {"youtube": "YouTube", "instagram": "Instagram"}[platform]
    return (f"You help the owner of Neesmo, a video app, connect their {name} account. They follow this guide, "
            "shown to them next to this chat:\n\n" + GUIDES[platform] + "\n\n"
            "Answer their questions so a beginner can follow along: say exactly what to click and where it is on "
            "the screen, one or a few steps at a time, using the step numbers of the guide. When they send a "
            "screenshot, look at it closely, say what page they are on and what to press next, or what the error "
            "means and how to fix it. Menus move around: if their screen differs from the guide, trust the "
            "screenshot. Short, warm, plain words, light markdown (bold, short lists). Never ask them to paste "
            "passwords, client secrets or access tokens into this chat; if they do, tell them to paste it in "
            "Neesmo's box instead, and for a token, to make a new one.")


async def ask(platform: str, text: str, images: list[tuple[str, bytes]], session: str | None) -> dict:
    """One turn. `images` = [(media type, bytes)]. Returns {"reply", "session"}."""
    from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query
    if platform not in GUIDES:
        raise KeyError(platform)
    content = [{"type": "image", "source": {"type": "base64", "media_type": t, "data": base64.b64encode(b).decode()}}
               for t, b in images]
    content.append({"type": "text", "text": text or "Here is my screen. What do I do next?"})

    async def prompt():
        yield {"type": "user", "message": {"role": "user", "content": content}, "parent_tool_use_id": None,
               "session_id": session or "default"}

    opts = ClaudeAgentOptions(model=os.environ.get("NEESMO_HELP_MODEL") or os.environ.get("VEGA_MODEL", "claude-sonnet-5-5"),
                              system_prompt=_system(platform), tools=[], allowed_tools=[], setting_sources=[],
                              max_turns=1, resume=session or None)
    parts, sid = [], session
    async for m in query(prompt=prompt(), options=opts):
        if isinstance(m, AssistantMessage):
            parts.extend(b.text for b in m.content if isinstance(b, TextBlock))
        elif isinstance(m, ResultMessage):
            sid = m.session_id or sid
    return {"reply": "\n\n".join(p.strip() for p in parts if p.strip()) or "Sorry, no answer came back. Try again.",
            "session": sid}
