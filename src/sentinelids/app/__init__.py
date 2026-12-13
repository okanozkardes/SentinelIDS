"""Skeleton for the local application package.

Mark the single-operator application and its session services. The application
may use the shared core and read approved files. It must never import research
modules or train models.

Keep this initializer inert. The UI owns Streamlit and explicit session
actions. Importing the package starts no server, creates no state and loads no
artifacts.
"""
