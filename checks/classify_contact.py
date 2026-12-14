def classify(a, b):
    A = a.split("/")
    B = b.split("/")
    if A[1] != B[1]:
        return "collision"
    if any("solder_terminal" in x for x in (a, b)) and any(
        "J7_" in x and "MOTOR" in x for x in (a, b)
    ):
        return "motor_solder_contact"
    if "Feedback_plated_lands" in (A[-1], B[-1]) and any("J7_" in x for x in (a, b)):
        return "feedback_solder_contact"
    return "collision"
