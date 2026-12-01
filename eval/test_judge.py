"""Verifie la regle de verdict, qui ne doit pas dependre de l'humeur du modele."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from judge import verdict_from

assert verdict_from("answer", [{"present": True}]) == "correct"
assert verdict_from("answer", [{"present": True}, {"present": False}]) == "partiel"
assert verdict_from("answer", [{"present": False}]) == "incorrect"
assert verdict_from("answer", []) == "incorrect"
assert verdict_from("abstain", [], refused=True) == "correct"
assert verdict_from("abstain", [{"present": False}], refused=False) == "incorrect"
assert verdict_from("clarify", [], clarified=True) == "correct"
assert verdict_from("clarify", [], clarified=False) == "incorrect"
print("judge ok")
