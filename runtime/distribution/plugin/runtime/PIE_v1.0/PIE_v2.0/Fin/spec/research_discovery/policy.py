"""Three-valued admission policy on explicitly computed Boolean faces."""
def admit(values, required):
    selected=[values[name] for name in required]
    return False if False in selected else None if None in selected else True
