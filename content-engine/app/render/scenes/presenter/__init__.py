"""The presenter shown in lesson videos. `Presenter` is the only name the scene engine uses: to change the character,
point this import at another module. A character takes a `Timeline`, exposes `mobject` and `attach(scene)`."""
from .mentor import Mentor as Presenter
from .timeline import Timeline

__all__ = ["Presenter", "Timeline"]
