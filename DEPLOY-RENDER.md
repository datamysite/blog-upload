# Connect Claude to your blog API — via Render (no VPS, no Nginx)

Because Hostinger shared hosting can't run the MCP server, we host it on **Render's free tier** and point it at your Laravel API. End result: you tell Claude "create a draft of X" and it appears in your `blogs` table as a draft.

**Files you need (all in this bundle):** `blog_mcp_server.py`, `requirements-mcp.txt`, `Dockerfile`.

---

## STEP 0 — Rotate your token first
You exposed your old token. In your Laravel `.env`, set a new `BLOG_API_TOKEN`, run `php artisan config:clear`. Use the NEW token in Step 3 below.

## STEP 1 — Put the three files in a GitHub repo
Create a new repo (private is fine) containing exactly:
```
blog_mcp_server.py
requirements-mcp.txt
Dockerfile
```
Push it to GitHub.

## STEP 2 — Create the Render service
1. Sign up at **render.com** (free), connect your GitHub.
2. **New → Web Service →** pick your repo.
3. Render auto-detects the Dockerfile. Settings:
   - **Runtime:** Docker
   - **Instance type:** Free
   - **Region:** closest to you

## STEP 3 — Set environment variables (in Render, under "Environment")
```
LARAVEL_API_BASE = https://datamysite.com/api/v1
LARAVEL_API_TOKEN = <your NEW token from Step 0>
```
Do **not** put the token in the code or the repo — only here.

## STEP 4 — Deploy and get your URL
Click **Create Web Service**. When it goes live, Render gives you a URL like:
```
https://datamysite-blog-mcp.onrender.com
```
Your MCP connector URL is that **plus `/mcp`**:
```
https://datamysite-blog-mcp.onrender.com/mcp
```
Check the Render **Logs** tab shows the server started with no errors.

## STEP 5 — Add it as a custom connector in Claude
**Pro / Max:** Customize → Connectors → **“+”** → **Add custom connector** →
- **Name:** `DataMysite Blog`
- **URL:** `https://datamysite-blog-mcp.onrender.com/mcp`
- Click **Add**.

**Team / Enterprise:** an Owner adds it first via **Organization settings → Connectors → Add custom connector**, then each member connects.

## STEP 6 — Turn it on and test
1. In a chat, click **“+”** (bottom-left) → **Connectors** → toggle **DataMysite Blog** on.
2. Say: **“List my draft blogs.”** If Claude returns your blog list, the whole chain works.
3. Then: **“Create a draft of the taxi advertising Dubai post.”** → it lands as a **draft**.
4. Review in your Laravel admin, then publish (or say “publish blog id 12”).

---

## Things to know
- **Free tier sleeps.** Render's free service spins down after ~15 min idle, so the first call after a pause takes 30–60s to wake. Fine for occasional posting. (Railway is an alternative with different idle behaviour; same Dockerfile works there.)
- **Security.** Your Laravel token is safe on Render (server-side). But the MCP URL itself is currently open to anyone who knows it — the `.onrender.com` name is unguessable, and the create tool only makes drafts, which limits risk. Before you rely on this heavily, tell me and I'll add OAuth so only your Claude account can call it.
- **Publishing stays gated.** The connector creates drafts; going live is a separate, deliberate step. That's intentional.
