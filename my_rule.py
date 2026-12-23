"""Write your own scheduling rule here, then run: python try_my_rule.py

For every call, each car makes an offer. Your rule turns an offer into a score, and the
car with the LOWEST score gets the call. An offer holds:

    offer["distance"]    floors between the car and the caller
    offer["arrival"]     seconds until the car picks the caller up
    offer["added_wait"]  extra waiting for everybody, including the caller
    offer["added_ride"]  extra riding for everybody, including the caller
"""


def my_rule(offer):
    return offer["distance"]  # the simplest rule there is. Can you beat it?
