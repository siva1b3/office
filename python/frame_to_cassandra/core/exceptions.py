class FieldError(ValueError):
    """A single input value failed conversion or validation."""

    def __init__(self, column: str, reason: str):
        self.column = column
        self.reason = reason
        super().__init__(f"{column}: {reason}")
