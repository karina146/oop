import json
from abc import ABC, abstractmethod


class TextBuffer:
    def __init__(self):
        self.text = ""

    def append(self, char):
        self.text += char

    def remove_last(self):
        if self.text:
            self.text = self.text[:-1]

    def get_text(self):
        return self.text


class SystemController:
    def __init__(self):
        self.volume = 50
        self.player_running = False

    def volume_up(self):
        self.volume += 20
        return f"volume increased +20% (current={self.volume}%)"

    def volume_down(self):
        self.volume -= 20
        return f"volume decreased -20% (current={self.volume}%)"

    def launch_player(self):
        self.player_running = True
        return "media player launched"

    def close_player(self):
        self.player_running = False
        return "media player closed"


class Command(ABC):
    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def undo(self):
        pass


class SymbolCommand(Command):
    def __init__(self, receiver: TextBuffer, char: str):
        self.receiver = receiver
        self.char = char

    def execute(self):
        self.receiver.append(self.char)
        return self.receiver.get_text()

    def undo(self):
        self.receiver.remove_last()
        return self.receiver.get_text()


class VolumeUpCommand(Command):
    def __init__(self, controller: SystemController):
        self.controller = controller

    def execute(self):
        return self.controller.volume_up()

    def undo(self):
        return self.controller.volume_down()


class VolumeDownCommand(Command):
    def __init__(self, controller: SystemController):
        self.controller = controller

    def execute(self):
        return self.controller.volume_down()

    def undo(self):
        return self.controller.volume_up()


class MediaPlayerCommand(Command):
    def __init__(self, controller: SystemController):
        self.controller = controller
        self.prev_state = False

    def execute(self):
        self.prev_state = self.controller.player_running
        return self.controller.launch_player()

    def undo(self):
        if not self.prev_state:
            return self.controller.close_player()
        return "nothing to undo"


class Keyboard:
    def __init__(self, output_file="output.txt"):
        self.bindings = {}
        self.history = []
        self.redo_stack = []
        self.output_file = output_file

        open(self.output_file, "w").close()

    def bind_key(self, key, command_factory):
        self.bindings[key] = command_factory

    def press_key(self, key):
        if key not in self.bindings:
            return

        command = self.bindings[key]()
        result = command.execute()

        self.history.append(command)
        self.redo_stack.clear()

        self._output(result)

    def undo(self):
        if not self.history:
            return

        command = self.history.pop()
        result = command.undo()
        self.redo_stack.append(command)
        self._output(result)

    def redo(self):
        if not self.redo_stack:
            return

        command = self.redo_stack.pop()
        result = command.execute()
        self.history.append(command)
        self._output(result)

    def _output(self, text):
        print(text)
        with open(self.output_file, "a") as f:
            f.write(text + "\n")

    def get_bindings(self):
        return self.bindings



class KeyboardState:
    def __init__(self, bindings):
        self.bindings = bindings


class KeyboardStateMapper:
    @staticmethod
    def to_dict(state: KeyboardState):
        return {
            "key_bindings": list(state.bindings.keys())
        }

    @staticmethod
    def from_dict(data):
        return KeyboardState(data["key_bindings"])


class KeyboardStateSerializer:
    @staticmethod
    def save(state: KeyboardState, filename="keyboard.json"):
        data = KeyboardStateMapper.to_dict(state)
        with open(filename, "w") as f:
            json.dump(data, f, indent=4)

    @staticmethod
    def load(filename="keyboard.json"):
        with open(filename, "r") as f:
            data = json.load(f)
        return KeyboardStateMapper.from_dict(data)


class KeyboardStateSaver:
    def __init__(self, keyboard: Keyboard):
        self.keyboard = keyboard

    def save(self):
        state = KeyboardState(self.keyboard.get_bindings())
        KeyboardStateSerializer.save(state)

    def restore(self):
        state = KeyboardStateSerializer.load()
        return state


# ==============================
# DEMO
# ==============================


text_buffer = TextBuffer()
system_controller = SystemController()

keyboard = Keyboard()

keyboard.bind_key("a", lambda: SymbolCommand(text_buffer, "a"))
keyboard.bind_key("b", lambda: SymbolCommand(text_buffer, "b"))
keyboard.bind_key("c", lambda: SymbolCommand(text_buffer, "c"))
keyboard.bind_key("d", lambda: SymbolCommand(text_buffer, "d"))

keyboard.bind_key("ctrl++", lambda: VolumeUpCommand(system_controller))
keyboard.bind_key("ctrl+-", lambda: VolumeDownCommand(system_controller))
keyboard.bind_key("ctrl+p", lambda: MediaPlayerCommand(system_controller))

keyboard.press_key("a")
keyboard.press_key("b")
keyboard.press_key("c")

keyboard.undo()
keyboard.undo()
keyboard.redo()

keyboard.press_key("ctrl++")
keyboard.press_key("ctrl+-")
keyboard.press_key("ctrl+p")
keyboard.press_key("d")
keyboard.undo()
keyboard.undo()

saver = KeyboardStateSaver(keyboard)
saver.save()
