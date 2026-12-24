"""Write your own scheduling rule here, then run: python try_my_rule.py

For every call, each car makes an offer. Your rule turns an offer into a score, and the
car with the LOWEST score gets the call. An offer holds:

    offer["distance"]    floors between the car and the caller
    offer["arrival"]     seconds until the car picks the caller up
    offer["added_wait"]  extra waiting for everybody, including the caller
    offer["added_ride"]  extra riding for everybody, including the caller
"""


def my_rule(offer):
    """The new caller comes first, but the others still count.

    - A delay to people already waiting counts half.
    - A longer ride counts a tenth, because waiting outside is worse than riding.
    - Each floor of distance costs half a second, so a close car wins a near tie and saves energy.
    """
    delay_to_others = offer["added_wait"] - offer["arrival"]
    return offer["arrival"] + 0.5 * delay_to_others + 0.1 * offer["added_ride"] + 0.5 * offer["distance"]
