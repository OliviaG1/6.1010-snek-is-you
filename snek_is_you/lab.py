"""
6.101 Lab:
Snek Is You
"""

# import typing  # optional import
# import pprint  # optional import
# import enum    # optional import

# NO ADDITIONAL IMPORTS!

# All words mentioned in lab. You can add words to these sets,
# but only these are guaranteed to have graphics.
NOUNS = {"SNEK", "FLAG", "ROCK", "WALL", "COMPUTER", "BUG"}
PROPERTIES = {"YOU", "WIN", "STOP", "PUSH", "DEFEAT", "PULL"}
VERBS = {"IS"}
CONJUNCTIONS = {"AND"}
WORDS = NOUNS | PROPERTIES | VERBS | CONJUNCTIONS

# Maps a keyboard direction to a (delta_row, delta_column) vector.
direction_vector = {
    "up": (-1, 0),
    "down": (+1, 0),
    "left": (0, -1),
    "right": (0, +1),
}


def new_game(level_description):
    """
    Given a description of a game state, create and return a game
    representation of your choice.

    The given description is a list of lists of lists of strs, where UPPERCASE
    strings represent word objects and lowercase strings represent graphical
    objects (as described in the lab writeup).

    For example, a valid level_description is:

    [
        [[], ['snek'], []],
        [['SNEK'], ['IS'], ['YOU']],
    ]

    The exact choice of representation is up to you; but note that what you
    return will be used as input to the other functions.
    """
    num_rows = len(level_description)
    num_columns = len(level_description[0])
    locations = {
        "snek_locations": set(),
        "rock_locations": set(),
        "wall_locations": set(),
        "flag_locations": set(),
        "bug_locations": set(),
        "computer_locations": set(),
        "text_locations": set(),
    }

    for i in range(num_rows):
        for j in range(num_columns):
            for object in level_description[i][j]:
                if object.islower():
                    locations[f"{object}_locations"].add((i, j))
                else:
                    locations["text_locations"].add((i, j, object))

    game_board = {
        "num_rows": num_rows,
        "num_cols": num_columns,
        "object_locations": locations,
    }
    return game_board


def dump_game(game):
    """
    Given a game representation (as returned from new_game), convert it back
    into a level description that would be a suitable input to new_game.

    This function is used by the GUI and tests to see what your game
    implementation has done, and it can also serve as a rudimentary way to
    print out the current state of your game for testing and debugging on your
    own.
    """
    num_rows = game["num_rows"]
    num_cols = game["num_cols"]
    level_description = []
    for i in range(num_rows):
        temp = []
        for j in range(num_cols):
            temp.append([])
        level_description.append(temp)

    for key, value in game["object_locations"].items():
        the_object = key.split("_")[0]
        for location in value:
            if the_object != "text":
                level_description[location[0]][location[1]].append(the_object)
            else:
                level_description[location[0]][location[1]].append(location[2])
    return level_description


def can_move(game, old_location, direction, noun_properties):
    "Recursively checks if an object at a given location can move in that direction"
    location = (old_location[0] + direction[0], old_location[1] + direction[1])
    if location[0] < 0 or location[1] < 0:
        return False
    if location[0] >= game["num_rows"]:
        return False
    if location[1] >= game["num_cols"]:
        return False
    push_objects = noun_properties["PUSH"]
    push_objects.add("text")
    stop_objects = noun_properties["STOP"]
    # get objects at where i want to be
    objects_here = set()

    for obj in push_objects | stop_objects:
        locs = game["object_locations"][f"{obj}_locations"]
        if any((r == location[0] and c == location[1]) for r, c, *rest in locs):
            objects_here.add(obj)

    # if theres nothing i can move
    if not objects_here:
        return True

    # if theres PUSH, try pushing them
    for obj in objects_here:
        if obj in push_objects:
            if not can_move(game, location, direction, noun_properties):
                return False

    # if theres STOP, i can't move
    for obj in objects_here:
        if obj in stop_objects and obj not in push_objects:
            return False

    return True


def move(game, mover_location, direction, mover_object, noun_properties, visited=None):
    """recursively moves. First, move everything that gets pushed. Then move yourself. Then move
    everything that gets pulled"""
    if visited is None:
        visited = set()
    move_id = (mover_object, mover_location)
    if move_id in visited:
        return

    visited.add(move_id)
    if len(mover_location) == 2:
        new_location = (
            mover_location[0] + direction[0],
            mover_location[1] + direction[1],
        )
    else:
        new_location = (
            mover_location[0] + direction[0],
            mover_location[1] + direction[1],
            mover_location[2],
        )

    push_objects = noun_properties["PUSH"]
    push_objects.add("text")
    for p_object in push_objects:
        push_locations = game["object_locations"][f"{p_object}_locations"]
        for r, c, *rest in push_locations.copy():
            if r == new_location[0] and c == new_location[1]:
                if can_move(game, (r, c, *rest), direction, noun_properties):
                    move(
                        game,
                        (r, c, *rest),
                        direction,
                        p_object,
                        noun_properties,
                        visited,
                    )

    movers_set = game["object_locations"][f"{mover_object}_locations"]
    movers_set.remove(mover_location)
    movers_set.add(new_location)

    behind_location = (
        mover_location[0] - direction[0],
        mover_location[1] - direction[1],
    )

    pull_objects = noun_properties["PULL"]
    for obj in pull_objects:
        pull_locations = game["object_locations"][f"{obj}_locations"]
        for r, c, *rest in pull_locations.copy():
            if r == behind_location[0] and c == behind_location[1]:
                if can_move(game, (r, c, *rest), direction, noun_properties):
                    move(game, (r, c, *rest), direction, obj, noun_properties, visited)
    return


def step_game(game, direction):
    """
    Given a game representation (as returned from new_game), modify that game
    representation in-place according to one step of the game.  The user's
    input is given by direction, which is one of the following:
    {'up', 'down', 'left', 'right'}.

    step_game should return a Boolean: True if the game has been won after
    updating the state, and False otherwise.
    """
    direction = direction_vector[direction]
    noun_properties = parse_rules(game)
    players = noun_properties["YOU"]
    to_move = []
    for player in players:
        player_locations = game["object_locations"][f"{player}_locations"]
        for location in player_locations.copy():
            if can_move(game, location, direction, noun_properties):
                to_move.append((location, player))
    if direction == (0, -1):
        to_move.sort()
    elif direction == (0, 1):
        to_move.sort(reverse=True)
    for location, player in to_move:
        move(game, location, direction, player, noun_properties)

    new_rules = parse_rules(game)
    players = new_rules["YOU"]
    defeats = new_rules["DEFEAT"]
    wins = new_rules["WIN"]

    apply_transformations(game, new_rules)

    for player in players:
        player_locations = game["object_locations"][f"{player}_locations"]
        for defeat in defeats:
            defeat_locations = game["object_locations"][f"{defeat}_locations"]
            to_remove = player_locations & defeat_locations
            if to_remove:
                player_locations -= to_remove

    for player in players:
        player_locations = game["object_locations"][f"{player}_locations"]
        for win in wins:
            win_locations = game["object_locations"][f"{win}_locations"]
            if player_locations & win_locations:
                return True
    return False


def parse_line(words, is_index):
    """parse a single line, starting from where the IS is in that line."""
    nouns = set()
    curr_index = is_index - 1
    while curr_index >= 0:
        if words[curr_index] in NOUNS:
            nouns.add(words[curr_index])
            if curr_index - 1 >= 0:
                if words[curr_index - 1] == "AND":
                    curr_index -= 2
                else:
                    break
            else:
                break
        else:
            break
    properties = set()
    curr_index = is_index + 1
    while curr_index < len(words):
        if words[curr_index] in PROPERTIES or words[curr_index] in NOUNS:
            properties.add(words[curr_index])
            if curr_index + 1 < len(words):
                if words[curr_index + 1] == "AND":
                    curr_index += 2
                else:
                    break
            else:
                break
        else:
            break
    return nouns, properties


def parse_rules(game):
    """
    Given a game representation (as returned from new_game), determine all
    rules that are present on the board (not including the implied rule that
    all text objects have the PUSH property).

    Return a dictionary that maps each predicate on the board (noun or
    property) to a set of the subjects that are associated with that predicate.
    The keys of the dictionary, and the strings in the associated sets, are
    case-insensitive (i.e., they can be either upper- or lower-case).
    """
    num_rows = game["num_rows"]
    num_cols = game["num_cols"]
    board = []
    for i in range(num_rows):
        temp = []
        for j in range(num_cols):
            temp.append("")
        board.append(temp)
    for word in game["object_locations"]["text_locations"]:
        board[word[0]][word[1]] = word[2]

    rules = {
        "YOU": set(),
        "STOP": set(),
        "PUSH": set(),
        "PULL": set(),
        "DEFEAT": set(),
        "WIN": set(),
        "BUG": set(),
        "COMPUTER": set(),
        "ROCK": set(),
        "WALL": set(),
        "SNEK": set(),
        "FLAG": set(),
    }

    for i in range(num_rows):
        for j in range(num_cols):
            if board[i][j] == "IS":
                hnouns, hproperties = parse_line(board[i], j)
                for property in hproperties:
                    for noun in hnouns:
                        rules[property].add(noun.lower())
    for j in range(num_cols):
        column = [row[j] for row in board]
        for i in range(num_rows):
            if board[i][j] == "IS":
                vnouns, vproperties = parse_line(column, i)
                for property in vproperties:
                    for noun in vnouns:
                        rules[property].add(noun.lower())
    return rules


def apply_transformations(game, rules):
    """apply transformations for NOUN IS NOUN"""
    snapshot = {k: set(v) for k, v in game["object_locations"].items()}
    mapping = {}
    noun_sets = {"snek", "rock", "wall", "flag", "bug", "computer"}

    for turned_into, turns_list in rules.items():
        if turned_into.lower() not in noun_sets:
            continue
        result = turned_into.lower()

        for got_turned in turns_list:
            if got_turned.lower() in noun_sets:
                mapping[got_turned.lower()] = result

    new_locations = {k: set() for k in snapshot}
    for property, locations in snapshot.items():
        prop_name = property.split("_")[0]
        if prop_name in mapping:
            new_locations[f"{mapping[prop_name]}_locations"] |= locations
        else:
            new_locations[property] |= locations
    game["object_locations"] = new_locations
