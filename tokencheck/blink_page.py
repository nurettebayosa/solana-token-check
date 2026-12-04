"""A small self-hosted Blink viewer: renders the Action card and signs the buy
with the visitor's own wallet (Phantom, Solflare, Backpack). Used because a
Blink should still work when third-party unfurlers are offline.
"""
from __future__ import annotations

import html
import json

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta property="og:title" content="{title}">
<meta property="og:description" content="{og_desc}">
<meta property="og:image" content="{icon}">
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; background: #0e1116;
         font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #e8ecf1; }}
  .card {{ width: min(440px, calc(100vw - 32px)); background: #181c23; border: 1px solid #262c36;
          border-radius: 20px; overflow: hidden; margin: 24px 0; }}
  .icon {{ display: block; width: 100%; aspect-ratio: 1 / 1; object-fit: cover; background: #11151b; }}
  .body {{ padding: 20px; }}
  .src {{ font-size: 13px; color: #8a94a6; margin: 0 0 6px; }}
  h1 {{ font-size: 20px; line-height: 1.3; margin: 0 0 12px; }}
  .desc {{ white-space: pre-line; color: #c5ccd6; font-size: 15px; margin: 0 0 18px; }}
  .row {{ display: flex; gap: 8px; margin-bottom: 8px; }}
  button {{ flex: 1; min-height: 44px; border: 0; border-radius: 12px; background: #2f6fed; color: #fff;
           font: 600 15px system-ui, sans-serif; cursor: pointer; }}
  button:hover {{ background: #255fd1; }}
  button:focus-visible, input:focus-visible {{ outline: 2px solid #9cc0ff; outline-offset: 2px; }}
  button:disabled {{ background: #3a2226; color: #f0a3ab; cursor: not-allowed; }}
  input {{ flex: 2; min-height: 44px; border-radius: 12px; border: 1px solid #333b47; background: #11151b;
          color: #e8ecf1; padding: 0 12px; font-size: 15px; }}
  .msg {{ font-size: 14px; color: #8a94a6; min-height: 21px; margin-top: 10px; }}
  .msg a {{ color: #9cc0ff; }}
  .foot {{ font-size: 12px; color: #6b7585; margin-top: 14px; word-break: break-all; }}
</style>
</head>
<body>
<main class="card">
  <img class="icon" src="{icon}" alt="">
  <div class="body">
    <p class="src">Token Check · Solana Action</p>
    <h1>{title}</h1>
    <p class="desc">{desc}</p>
    <div id="actions">{buttons}</div>
    <p class="msg" id="msg" role="status">{msg}</p>
    <p class="foot">Blink URL: solana-action:{action_url}</p>
  </div>
</main>
<script type="module">
const ACTION = {action_json};
const msg = document.getElementById("msg");
const say = (t) => {{ msg.innerHTML = t; }};
function wallet() {{
  return window.phantom?.solana || window.solflare || window.backpack || window.solana || null;
}}
async function buy(href) {{
  const w = wallet();
  if (!w) {{ say("Open this page in a Solana wallet browser (Phantom, Solflare, Backpack) to buy."); return; }}
  try {{
    say("Connecting wallet…");
    const res = await w.connect();
    const account = (res?.publicKey || w.publicKey).toString();
    say("Checking the token again and building the swap…");
    const r = await fetch(href, {{ method: "POST", headers: {{ "Content-Type": "application/json" }},
                                   body: JSON.stringify({{ account }}) }});
    const data = await r.json();
    if (!r.ok) {{ say(data.message || "The server refused this buy."); return; }}
    const {{ VersionedTransaction }} = await import("https://esm.sh/@solana/web3.js@1.98.0");
    const raw = Uint8Array.from(atob(data.transaction), (c) => c.charCodeAt(0));
    const tx = VersionedTransaction.deserialize(raw);
    say("Approve the transaction in your wallet…");
    const sent = await w.signAndSendTransaction(tx);
    const sig = sent.signature || sent;
    say(`Sent. <a href="https://solscan.io/tx/${{sig}}" target="_blank" rel="noopener">View on Solscan</a>`);
  }} catch (e) {{
    say("Cancelled or failed: " + (e?.message || e));
  }}
}}
document.querySelectorAll("button[data-href]").forEach((b) => b.addEventListener("click", () => buy(b.dataset.href)));
const form = document.getElementById("amount-form");
if (form) form.addEventListener("submit", (e) => {{
  e.preventDefault();
  const v = parseFloat(form.amount.value);
  if (!(v > 0)) {{ say("Enter an amount in SOL."); return; }}
  buy(form.dataset.href.replace("{{amount}}", String(v)));
}});
</script>
</body>
</html>"""


def render_blink_page(card: dict, action_url: str) -> str:
    e = html.escape
    acts = card["links"]["actions"]
    if card.get("disabled"):
        buttons = f'<div class="row"><button disabled>{e(acts[0]["label"])}</button></div>'
        msg = e((card.get("error") or {}).get("message", ""))
    else:
        fixed = [a for a in acts if not a.get("parameters")]
        custom = next((a for a in acts if a.get("parameters")), None)
        buttons = '<div class="row">' + "".join(
            f'<button data-href="{e(a["href"])}">{e(a["label"])}</button>' for a in fixed) + "</div>"
        if custom:
            buttons += (f'<form class="row" id="amount-form" data-href="{e(custom["href"])}">'
                        f'<input name="amount" type="number" step="any" min="0.001" max="50" '
                        f'placeholder="SOL amount" aria-label="SOL amount">'
                        f'<button type="submit">{e(custom["label"])}</button></form>')
        msg = ""
    return PAGE.format(
        title=e(card["title"]), og_desc=e(card["description"].split("\n")[0]), icon=e(card["icon"]),
        desc=e(card["description"]), buttons=buttons, msg=msg, action_url=e(action_url),
        action_json=json.dumps(action_url),
    )
