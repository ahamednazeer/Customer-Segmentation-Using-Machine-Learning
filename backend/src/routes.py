from flask import Flask
from .routes_auth import register_auth_routes
from .routes_data import register_data_routes
from .routes_segment import register_segment_routes
from .routes_visualize import register_visualize_routes
from .routes_export import register_export_routes


def register_routes(app: Flask, settings):
    register_auth_routes(app, settings)
    register_data_routes(app, settings)
    register_segment_routes(app, settings)
    register_visualize_routes(app, settings)
    register_export_routes(app, settings)