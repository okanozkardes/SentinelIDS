"""Skeleton for the SentinelIDS package.

Mark the namespace shared by the offline research CLI and the local
application. Both may use the core independently. Exchange between them is
limited to reviewed, versioned files.

Keep this initializer inert. Entry points own all runtime setup. Importing
this package must never register components, access the network, fit models or
load artifacts.
"""
