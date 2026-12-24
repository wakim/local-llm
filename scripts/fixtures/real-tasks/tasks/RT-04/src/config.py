"""Dotted-path helpers for nested config dictionaries."""


def get_path(cfg, path, default=None):
    raise NotImplementedError


def set_path(cfg, path, value):
    raise NotImplementedError


def delete_path(cfg, path):
    raise NotImplementedError
