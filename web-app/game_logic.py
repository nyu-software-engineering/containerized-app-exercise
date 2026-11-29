import random

GESTURES = [
    "open_palm",
    "fist",
    "thumbs_up",
    "peace_sign",
    "pointing",
    "finger_gun",
    "rock_horns",
    "three_fingers",
    "shaka",
    "pinky_up",
]


class Round:
    def __init__(self):
        self.score = 0
        self.gesture = None
        self.simon_says = False
        self.in_progress = True

    def instruction(self) -> str:
        self.simon_says = random.random() < 0.5
        self.gesture = random.choice(GESTURES)
        return ("Simon says: " if self.simon_says else "") + self.gesture

    def score_gesture(self, detected_gesture: str | None) -> bool:
        """Returns True if the player survived this instruction."""
        if self.gesture is None:
            raise RuntimeError("No active instruction")
        matched = detected_gesture == self.gesture
        correct = matched if self.simon_says else not matched
        if correct:
            self.score += 1
        else:
            self.in_progress = False
        self.gesture = None
        return correct


class Game:
    def __init__(self, max_rounds: int = 5):
        self.max_rounds = max_rounds
        self.rounds_left = max_rounds
        self.best_score = 0
        self.cr = None  # current round

    def start_round(self) -> str:
        if self.cr is not None:
            return "A round is already in progress."
        if self.rounds_left <= 0:
            return f"This game has ended. Your best score was {self.best_score}."
        self.cr = Round()
        self.rounds_left -= 1
        return "Round started."

    def take_instruction(self) -> str:
        if self.cr is None:
            return "Please start a round."
        return self.cr.instruction()

    def score_gesture(self, gesture: str | None) -> str:
        if self.cr is None:
            return "Please start a round."
        if self.cr.gesture is None:
            return "Take an instruction first."
        if self.cr.score_gesture(gesture):
            return f"Correct! Score: {self.cr.score}"
        score = self.cr.score
        self.best_score = max(self.best_score, score)
        self.cr = None
        return (
            f"This round is over. Your score was {score} "
            f"and your best score is {self.best_score}."
        )

    def get_state(self) -> dict:
        return dict(vars(self))

    def reset(self) -> str:
        self.rounds_left = self.max_rounds
        self.best_score = 0
        self.cr = None
        return "Your game has been reset."
