import pandas as pd
from pandas.io.formats.style import Styler

from src.components.dataframe_formatting import (
    format_dataframe_for_display,
    scientific_if_long_decimal,
)


def test_scientific_if_long_decimal_formats_only_long_decimals():
    assert scientific_if_long_decimal(0.00005) == "5.0000e-05"
    assert scientific_if_long_decimal(1.23456) == "1.2346e+00"
    assert scientific_if_long_decimal(1.2345) == "1.2345"
    assert scientific_if_long_decimal(2) == "2"


def test_format_dataframe_for_display_preserves_dataframe_values_under_styler():
    data = pd.DataFrame({"p_value": [0.00005], "label": ["hit"]})
    styled = format_dataframe_for_display(data)

    assert isinstance(styled, Styler)
    assert styled.data.loc[0, "p_value"] == 0.00005
