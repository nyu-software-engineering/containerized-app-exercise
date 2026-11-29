"""Tests for the Simon Says gesture game logic."""

from game_logic import Game, Round


def set_instruction(r, simon_says, gesture):
    """Set the current instruction directly instead of relying on random."""
    r.simon_says = simon_says
    r.gesture = gesture


def test_instruction_text():
    """Instruction text has the 'Simon says' prefix only when simon_says is set."""
    r = Round()
    for _ in range(50):
        text = r.instruction()
        assert text == ("Simon says: " if r.simon_says else "") + r.gesture


def test_simon_says_scoring():
    """With 'Simon says', the matching gesture scores and a wrong one ends the round."""
    r = Round()
    set_instruction(r, True, "shaka")
    assert r.score_gesture("shaka")
    set_instruction(r, True, "shaka")
    assert not r.score_gesture("fist")
    assert r.score == 1 and not r.in_progress


def test_no_simon_scoring():
    """Without 'Simon says', a different gesture scores and copying it ends the round."""
    r = Round()
    set_instruction(r, False, "shaka")
    assert r.score_gesture("fist")
    set_instruction(r, False, "shaka")
    assert not r.score_gesture("shaka")
    assert r.score == 1


def test_instruction_cannot_be_scored_twice():
    """Scoring the same instruction a second time raises RuntimeError."""
    r = Round()
    set_instruction(r, True, "shaka")
    r.score_gesture("shaka")
    try:
        r.score_gesture("shaka")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass


def test_requires_round_and_instruction():
    """Scoring asks for a round first, then for an instruction."""
    g = Game()
    assert g.score_gesture("fist") == "Please start a round."
    g.start_round()
    assert g.score_gesture("fist") == "Take an instruction first."


def test_best_score_and_game_end():
    """The game keeps the highest round score and ends when rounds run out."""
    g = Game(2)
    for streak in [2, 1]:
        assert g.start_round() == "Round started."
        for _ in range(streak):
            set_instruction(g.cr, True, "fist")
            g.score_gesture("fist")
        set_instruction(g.cr, True, "fist")
        g.score_gesture("shaka")  # lose the round
    assert g.start_round() == "This game has ended. Your best score was 2."


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"\n{len(tests)} tests passed")
