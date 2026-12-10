"""Pedestrian-dynamics animation tool.

Consumes the C simulation's position-output files and renders an animation
of pedestrians moving inside the room. Decoupled from simulation internals:
the only place room geometry lives is the shape registry in ``geometry`` and
the metadata parser in ``metadata``.
"""

__all__ = ["metadata", "parser", "geometry", "render"]
