"""Prompt text. Coordinates are on a 0-999 grid over the image the model sees."""

START = '{"tool":"'  # the reply's first characters, written by the agent so the model names an action at once

RULES = '''You play a real-time browser game from screenshots. The game keeps running while you decide.
Goal: the highest score described in the brief. Reply with one JSON action:

{"tool":"click","params":{"x":500,"y":500}}
    left click at x, y
{"tool":"move","params":{"x":500,"y":500}}
    move the pointer to x, y without clicking
{"tool":"press_key","params":{"key":"Space"}}
    press a key once
{"tool":"sequence","params":{"steps":[{"keys":["w","a"],"buttons":["left"],"x":500,"y":500,"duration_ms":0}]}}
    keep these keys and the left mouse button down, with the pointer at x, y, until your next action
    (keys or buttons may be empty lists)

Coordinates are on a 0-999 grid over the image: x from 0 (left edge) to 999 (right edge), y from 0 (top edge)
to 999 (bottom edge). If a menu or game-over screen shows, start the game the way the brief or the screen says.
If your previous action did not change the screen, try something different.'''


def brief(info: dict, last_action: str, feedback: str) -> str:
    return (
        f"Brief: {info.get('description', '')} Controls: {info.get('controls', '')}\n"
        f"Previous action: {last_action}. {feedback} Your action:"
    )
