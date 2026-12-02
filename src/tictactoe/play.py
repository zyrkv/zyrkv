import json
import os
import random
import re

REPO = os.environ.get("GITHUB_REPOSITORY", "zyrkv/zyrkv")
TITLE = os.environ.get("ISSUE_TITLE", "")
MSG_FILE = os.environ.get("MSG_FILE", "/tmp/ttt_msg.txt")
STATE_FILE = "tictactoe/state.json"
README = "README.md"
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def new_state(stats=None):
    return {"board": [""] * 9, "over": False, "result": "", "stats": stats or {"bot": 0, "draw": 0, "human": 0}}


def load():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return new_state()


def save(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def winner(b):
    for a, c, d in LINES:
        if b[a] and b[a] == b[c] == b[d]:
            return b[a]
    return None


def minimax(b, turn, depth):
    w = winner(b)
    if w == "X":
        return 10 - depth
    if w == "O":
        return depth - 10
    if all(b):
        return 0
    moves = [i for i in range(9) if not b[i]]
    if turn == "X":
        best = -99
        for m in moves:
            b[m] = "X"
            best = max(best, minimax(b, "O", depth + 1))
            b[m] = ""
        return best
    best = 99
    for m in moves:
        b[m] = "O"
        best = min(best, minimax(b, "X", depth + 1))
        b[m] = ""
    return best


def bot_move(b):
    best_score, best = -99, []
    for m in [i for i in range(9) if not b[i]]:
        b[m] = "X"
        score = minimax(b, "O", 1)
        b[m] = ""
        if score > best_score:
            best_score, best = score, [m]
        elif score == best_score:
            best.append(m)
    return random.choice(best)


def settle(state):
    b = state["board"]
    w = winner(b)
    if w == "X":
        state["over"], state["result"] = True, "bot"
        state["stats"]["bot"] += 1
    elif w == "O":
        state["over"], state["result"] = True, "human"
        state["stats"]["human"] += 1
    elif all(b):
        state["over"], state["result"] = True, "draw"
        state["stats"]["draw"] += 1


def render(state):
    b, over = state["board"], state["over"]
    base = f"https://github.com/{REPO}/issues/new"
    body = "Apenas+clique+em+Submit+new+issue.+O+tabuleiro+atualiza+em+alguns+segundos."
    rows = []
    for r in range(3):
        tds = []
        for c in range(3):
            i = r * 3 + c
            if b[i] == "X":
                sym = "❌"
            elif b[i] == "O":
                sym = "⭕"
            elif over:
                sym = "⬜"
            else:
                sym = f'<a href="{base}?title=ttt%7Cmove%7C{i}&body={body}">⬜</a>'
            tds.append(f'<td align="center" width="80" height="80"><h1>{sym}</h1></td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    table = '<table align="center">' + "".join(rows) + "</table>"

    if over:
        status = {
            "bot": "💀 Eu venci! Quer tentar de novo?",
            "draw": "🤝 Empate! Você foi bem.",
            "human": "😮 Você ganhou! Impressionante.",
        }[state["result"]]
        status += f' <a href="{base}?title=ttt%7Creset&body={body}"><b>🔄 Novo jogo</b></a>'
    else:
        status = "🎯 Sua vez! Você joga com ⭕. Clique em um ⬜ para jogar."

    s = state["stats"]
    score = f"🏆 Placar: **zyrkv {s['bot']}** × Visitantes {s['human']} · Empates {s['draw']}"
    return (
        '<div align="center">\n\n'
        f"{table}\n\n{status}\n\n{score}\n\n"
        "</div>"
    )


def update_readme(state):
    with open(README, encoding="utf-8") as f:
        text = f.read()
    block = "<!-- TTT-START -->\n" + render(state) + "\n<!-- TTT-END -->"
    new = re.sub(r"<!-- TTT-START -->.*?<!-- TTT-END -->", lambda _: block, text, flags=re.DOTALL)
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)


def say(text):
    with open(MSG_FILE, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    m = re.fullmatch(r"ttt\|(?:move\|([0-8])|(reset))", TITLE.strip())
    if not m:
        say("Jogada inválida. Use os links do tabuleiro no perfil.")
        return
    state = load()
    if m.group(2):
        state = new_state(state["stats"])
        say("🔄 Novo jogo começado! Sua vez com ⭕.")
    else:
        i = int(m.group(1))
        b = state["board"]
        if state["over"]:
            say("O jogo já acabou. Clique em **Novo jogo** no perfil.")
        elif b[i]:
            say("Essa casa já está ocupada. Escolha outra.")
        else:
            b[i] = "O"
            settle(state)
            if not state["over"]:
                b[bot_move(b)] = "X"
                settle(state)
            result = {
                "bot": "💀 Eu venci! Tente de novo.",
                "draw": "🤝 Deu empate!",
                "human": "😮 Você ganhou!",
            }.get(state["result"], "Joguei o ❌. Sua vez!")
            say(result)
    save(state)
    update_readme(state)


if __name__ == "__main__":
    main()
