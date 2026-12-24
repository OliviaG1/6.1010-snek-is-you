#!/usr/bin/env python3
import os
import sys
import copy
import json

import lab

sys.setrecursionlimit(10000)

import pytest

TEST_DIRECTORY = os.path.dirname(__file__)


def check_and_format_output(output, test_case_number):
    assert isinstance(
        output, dict
    ), f"[TEST CASE #{test_case_number}] parse_rules should produce a dictionary"

    formatted_output = {}
    for k, v in output.items():
        try:
            formatted_output[k.upper()] = v
        except AttributeError:
            assert (
                False
            ), f"[TEST CASE #{test_case_number}] The output dictionary's keys should always be strings. The key '{k}' is not."

        assert isinstance(
            v, set
        ), f"[TEST CASE #{test_case_number}] All values in the dictionary should be sets! The key '{k}' is mapped to a value of type {type(v)}"

        try:
            formatted_output[k.upper()] = {item.upper() for item in v}
        except AttributeError:
            assert (
                False
            ), f"[TEST CASE #{test_case_number}] The key '{k}' maps to a set containing non-string elements. The set is {v}"

    return formatted_output


def compare_rules(expected, outputted, test_case_number):
    formatted_output = check_and_format_output(outputted, test_case_number)

    missing_keys = expected.keys() - formatted_output.keys()
    assert (
        missing_keys == set()
    ), f"[TEST CASE #{test_case_number}] Output is missing the following keys: {missing_keys}"

    for k, expected_v in expected.items():
        outputted_v = formatted_output[k]

        missing_values = expected_v - outputted_v
        assert (
            len(missing_values) == 0
        ), f"[TEST CASE #{test_case_number}] Output is missing the following nouns for the {k} rule: {missing_values}"

        extra_values = outputted_v - expected_v
        assert (
            len(extra_values) == 0
        ), f"[TEST CASE #{test_case_number}] Output has the following unexpected/extra values for the {k} rule: {extra_values}"

    extra_keys = formatted_output.keys() - expected.keys()
    for k in extra_keys:
        assert (
            len(formatted_output[k]) == 0
        ), f"[TEST CASE #{test_case_number}] The key '{k}' should either 1) not exist in the parse_rules dictionary or 2) should map to an empty set."


def check_dump_rules(filename):
    test_case_number = filename.split("_")[0]
    with open(os.path.join(TEST_DIRECTORY, "test_levels", f"{filename}.json")) as f:
        level = json.load(f)
    with open(
        os.path.join(
            TEST_DIRECTORY, "test_outputs", "rule_outputs", f"rules_{filename}.json"
        ),
        "rb",
    ) as f:
        expected_rules = {k: set(v) for k, v in json.load(f).items()}

    game = lab.new_game(level)
    outputted_rules = lab.parse_rules(game)
    compare_rules(expected_rules, outputted_rules, test_case_number)


def compare_boards(your_board, expected_board, prefix=""):
    if len(your_board) != len(expected_board):
        return f"{prefix}board had wrong size"
    for rn, (your_row, expected_row) in enumerate(zip(your_board, expected_board)):
        if len(your_row) != len(expected_row):
            return f"{prefix}row {rn} had wrong size"
        for cn, (your_cell, expected_cell) in enumerate(zip(your_row, expected_row)):
            if set(your_cell) != set(expected_cell):
                return f"{prefix}objects at location ({rn},{cn}) don't match"


def compare_simulation(filename):
    with open(os.path.join(TEST_DIRECTORY, "test_levels", f"{filename}.json")) as f:
        level = json.load(f)
    with open(os.path.join(TEST_DIRECTORY, "test_inputs", f"{filename}.txt")) as f:
        inputs = f.read().strip().splitlines(False)
    with open(
        os.path.join(TEST_DIRECTORY, "test_outputs", f"{filename}.json"), "rb"
    ) as f:
        outputs = json.load(f)

    assert len(inputs) == len(outputs) != 0

    game = lab.new_game(copy.deepcopy(level))
    err_msg = compare_boards(lab.dump_game(game), level)
    if err_msg is not None:
        assert False, f"Unexpected results at setup: {err_msg}"
    for ix, (direction, (exp_dump, exp_win)) in enumerate(zip(inputs, outputs)):
        original_dump = json.dumps(lab.dump_game(game))
        victory = lab.step_game(game, direction)
        err_msg = compare_boards(lab.dump_game(game), exp_dump)
        if err_msg is not None:
            assert (
                False
            ), f"Unexpected results in step {ix}, moving {direction} starting from the following board ({err_msg}):\n\n{original_dump}\n\nYou can copy/paste this representation into the GUI to test."
        assert (
            victory == exp_win
        ), f"Incorrect victory check in step {ix}, moving {direction} starting from the following board (expected {exp_win} after moving):\n\n{original_dump}\n\nYou can copy/paste this representation into the GUI to test."


test_cases = [
    i.rsplit(".", 1)[0]
    for i in sorted(os.listdir(os.path.join(TEST_DIRECTORY, "test_levels")))
]


def test_game_creation_and_dumping():
    for filename in test_cases:
        test_case_number = filename.split("_")[0]
        with open(os.path.join(TEST_DIRECTORY, "test_levels", f"{filename}.json")) as f:
            level = json.load(f)
        game = lab.new_game(copy.deepcopy(level))
        output = lab.dump_game(game)
        compare_boards(output, level, f"[TEST CASE #{test_case_number}] ")


@pytest.mark.parametrize("sim", test_cases)
def test_simulation(sim):
    compare_simulation(sim)


CONTAINS_AND_OR_NOUNS = {
    "19_win_and_snek_is_you",
    "20_stop_and_push",
    "26_ive_got_a_blank_space_baby",
    "33_snek_blank_and_is",
    "40_and_and_and_and_and_and_is",
    "41_and_is_and",
    "42_chained_nouns",
    "43_chained_nouns2",
    "44_computer_is_push_and_pull",
    "45_defeat_order",
    "46_defeat_order2",
    "47_is_vs_and",
    "48_is_you_and_defeat",
    "50_snek_is_bug_is_snek",
    "51_weird_corner_you",
}


def test_rules_no_and_no_nouns():
    for filename in test_cases:
        if filename not in CONTAINS_AND_OR_NOUNS:
            check_dump_rules(filename)


def test_rules_with_and():
    for filename in test_cases:
        if filename in CONTAINS_AND_OR_NOUNS:
            check_dump_rules(filename)
