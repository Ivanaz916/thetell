"""Registry of tells. To add one, write a module with a build() function and list it here."""
from . import renewable_default

# Each entry is a function that returns a card. Cards appear in this order.
TELLS = [
    renewable_default.build,
]

# Empty slots shown after the live cards: (title, description).
UPCOMING = [
    (
        "The other half of the bill",
        "Capacity, transmission and delivery costs that a community electricity program can't change.",
    ),
    (
        "Who actually chooses green?",
        "How many residents opt down to the basic product, or up to the greenest one, as prices move.",
    ),
]
