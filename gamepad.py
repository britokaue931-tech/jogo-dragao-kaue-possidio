# -*- coding: utf-8 -*-
"""Controle (gamepad/joystick): traduz botões, D-pad e analógico em teclas do teclado.

Assim o controle usa exatamente a mesma lógica do teclado (menus, pulo, habilidades e
pausa), sem caminhos de código duplicados.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Set, Tuple

import pygame

from config import GAMEPAD_BUTTON_KEYS, GAMEPAD_STICK_DEADZONE

Source = Tuple[str, int, int]     # (tipo, instância do aparelho, botão/eixo/hat)


def _direction_keys(x: float, y: float, deadzone: float) -> Set[int]:
    """Setas pressionadas. Entrada no sentido da tela: `y` positivo aponta para baixo."""
    keys: Set[int] = set()
    if x <= -deadzone:
        keys.add(pygame.K_LEFT)
    elif x >= deadzone:
        keys.add(pygame.K_RIGHT)
    if y <= -deadzone:
        keys.add(pygame.K_UP)
    elif y >= deadzone:
        keys.add(pygame.K_DOWN)
    return keys


def _key_event(event_type: int, key: int) -> pygame.event.Event:
    return pygame.event.Event(event_type, key=key, mod=0, unicode="", scancode=0)


class GamepadInput:
    """Converte eventos de controle em KEYDOWN/KEYUP.

    Guarda quais teclas cada botão ou direcional está segurando, então a soltura
    correta é sempre enviada, mesmo se o modo de entrada mudar enquanto o botão está preso.
    """

    def __init__(self) -> None:
        self._devices: Dict[int, pygame.joystick.JoystickType] = {}
        self._held: Dict[Source, Set[int]] = {}
        self._axes: Dict[int, List[float]] = {}
        self._open_connected()

    @property
    def connected(self) -> bool:
        return bool(self._devices)

    def rumble(self, low: float, high: float, milliseconds: int) -> None:
        """Vibra os controles que têm suporte; os demais são ignorados."""
        for device in self._devices.values():
            try:
                device.rumble(low, high, milliseconds)
            except (AttributeError, pygame.error):
                pass

    def _open_connected(self) -> None:
        try:
            count = pygame.joystick.get_count()
        except pygame.error:          # plataforma sem suporte a joystick (ex.: navegador)
            return
        for index in range(count):
            self._open(index)

    def _open(self, device_index: int) -> None:
        try:
            device = pygame.joystick.Joystick(device_index)
        except pygame.error:
            return
        # O objeto precisa ficar guardado: se for coletado, o aparelho deixa de enviar eventos.
        self._devices[device.get_instance_id()] = device

    def process(self, events: Iterable[pygame.event.Event], menu_mode: bool) -> List[pygame.event.Event]:
        """Devolve os eventos com os de controle trocados por teclas.

        `menu_mode` indica se o D-pad e o analógico devem navegar (menus) ou ficar parados (partida).
        """
        output: List[pygame.event.Event] = []
        for event in events:
            kind = event.type
            if kind == pygame.JOYDEVICEADDED:
                self._open(event.device_index)
            elif kind == pygame.JOYDEVICEREMOVED:
                self._devices.pop(event.instance_id, None)
                output.extend(self._release_device(event.instance_id))
                if not menu_mode:        # controle caiu no meio do voo: pausa
                    output.append(_key_event(pygame.KEYDOWN, pygame.K_ESCAPE))
            elif kind in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
                key = GAMEPAD_BUTTON_KEYS.get(event.button)
                pressed = kind == pygame.JOYBUTTONDOWN and key is not None
                keys = {key} if pressed else set()
                output.extend(self._update(("button", event.instance_id, event.button), keys))
            elif kind == pygame.JOYHATMOTION:
                x, hat_y = event.value
                keys = _direction_keys(x, -hat_y, 0.5) if menu_mode else set()   # hat: y=1 é "cima"
                output.extend(self._update(("hat", event.instance_id, event.hat), keys))
            elif kind == pygame.JOYAXISMOTION and event.axis in (0, 1):
                axes = self._axes.setdefault(event.instance_id, [0.0, 0.0])
                axes[event.axis] = event.value
                keys = _direction_keys(axes[0], axes[1], GAMEPAD_STICK_DEADZONE) if menu_mode else set()
                output.extend(self._update(("stick", event.instance_id, 0), keys))
            else:
                output.append(event)
        return output

    def _update(self, source: Source, keys: Set[int]) -> List[pygame.event.Event]:
        """Compara com o que a origem já segurava e gera só as diferenças."""
        previous = self._held.get(source, set())
        events = [_key_event(pygame.KEYUP, key) for key in sorted(previous - keys)]
        events += [_key_event(pygame.KEYDOWN, key) for key in sorted(keys - previous)]
        if keys:
            self._held[source] = set(keys)
        else:
            self._held.pop(source, None)
        return events

    def _release_device(self, instance_id: int) -> List[pygame.event.Event]:
        """Solta tudo o que um controle desconectado estava segurando."""
        self._axes.pop(instance_id, None)
        events: List[pygame.event.Event] = []
        for source in [s for s in self._held if s[1] == instance_id]:
            events.extend(self._update(source, set()))
        return events
