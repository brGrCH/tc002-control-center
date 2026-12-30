"""Integration behavior checks with a simulated Home Assistant runtime and clock."""

import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
from struct import pack
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

source = Path(__file__).resolve().parents[1] / 'custom_components/tc002_control_center'


def fake_module(name, **attributes):
    module = ModuleType(name)
    module.__dict__.update(attributes)
    sys.modules[name] = module
    return module


fake_module('tc002_control_center', __path__=[str(source)])
model = import_module('tc002_control_center.model')
class AwtrixError(Exception):
    def __init__(self, code, message, *, status=None):
        super().__init__(message)
        self.code, self.status = code, status


class Store:
    data = {}
    diagnostics = {}
    backups = {}
    async def async_load(self):
        if self.key.endswith('.diagnostics'):
            return deepcopy(Store.diagnostics.get(self.key))
        if self.key.count('.') > 1 and self.key.endswith('.backup'):
            return deepcopy(Store.backups.get(self.key))
        return deepcopy(self.data)

    def __init__(self, _hass, _version, key, **_kwargs):
        self.key = key

    async def async_save(self, value):
        if self.key.endswith('.diagnostics'):
            Store.diagnostics[self.key] = deepcopy(value)
            return
        if self.key.count('.') > 1 and self.key.endswith('.backup'):
            Store.backups[self.key] = deepcopy(value)
            return
        Store.data = deepcopy(value)

    def async_delay_save(self, func, _delay):
        Store.diagnostics[self.key] = deepcopy(func())


fake_module('tc002_control_center.client', AwtrixError=AwtrixError)
fake_module('homeassistant', __path__=[])
fake_module('homeassistant.components', mqtt=SimpleNamespace(is_connected=lambda _hass: True))
recorder_module = fake_module('homeassistant.components.recorder', get_instance=lambda hass: vars(hass)['recorder'],
                              history=SimpleNamespace(get_significant_states=None))
fake_module('homeassistant.core', Context=object, callback=lambda function: function)
fake_module('homeassistant.exceptions', HomeAssistantError=RuntimeError)
fake_module('homeassistant.helpers', __path__=[])
fake_module('homeassistant.helpers.dispatcher', async_dispatcher_send=lambda hass, signal, data: hass.input_events.append((signal, data)))
fake_module('homeassistant.helpers.event', async_call_later=None, async_track_state_change_event=lambda *args: lambda: None,
            async_track_time_interval=None, async_track_time_change=None)
fake_module('homeassistant.helpers.storage', Store=Store)
fake_module('homeassistant.util', dt=SimpleNamespace(as_local=lambda when: when))
runtime = import_module('tc002_control_center.runtime')
rotation = import_module('tc002_control_center.rotation')
schedule = import_module('tc002_control_center.schedule')


class Clock:
    def __init__(self):
        self.uid = '0123456789ab'
        self.apps, self.notifications, self.requests = {}, [], []
        self.sounds = []
        self.alert_playing = False
        self.error = None

    async def request(self, method, path, payload=None):
        self.requests.append((method, path))
        if method == 'GET' and path == 'device':
            return {'uid': self.uid, 'version': '1.2.3'}
        if method == 'GET' and path == 'apps':
            return [{'name': name, 'origin': 'pushed', 'present': True, 'inLoop': True} for name in self.apps]
        if method == 'GET' and path == 'settings':
            return {'scroll': {'speed': 100}, 'autoTransition': True}
        if method == 'GET' and path == 'capabilities':
            return {'transitions': ['Fade', 'Slide'], 'audio': {'rtttl': True, 'speech': True}}
        if method == 'GET' and path == 'audio':
            return {'alert': {'playing': self.alert_playing}}
        if method == 'GET' and path == 'audio/melodies':
            return {'melodies': [{'name': 'bell', 'valid': True}, {'name': 'broken', 'valid': False}]}
        if method == 'GET' and path == 'audio/mp3':
            return {'files': [{'name': 'ding.mp3'}], 'scripts': [{'name': 'Racer', 'files': [{'name': 'boost.mp3'}]}]}
        if method == 'PUT' and path.startswith('apps/pushed/'):
            if self.error:
                raise self.error
            self.apps[path.rsplit('/', 1)[1]] = payload
        elif method == 'DELETE' and path.startswith('apps/'):
            self.apps.pop(path.rsplit('/', 1)[1], None)
        elif method == 'POST' and path == 'notifications':
            self.notifications.append(payload)
        elif method == 'DELETE' and path.startswith('notifications/'):
            self.notifications.append({'dismissed': path.split('/')[1]})
        elif method == 'POST' and path == 'audio/play':
            self.sounds.append(payload.get('file') or payload.get('rtttl') or payload['speech'])
        else:
            raise AssertionError((method, path))
        return {'ok': True}


def time_config(face='sheet', days=('sunday', 'saturday')):
    return {'name': 'Time', 'fields': [
        {'key': 'clockFace', 'type': 'select', 'options': ['sheet', 'ring', 'big'],
         'group': 'time', 'path': ['clockFace'], 'value': face},
        {'key': 'timeColor', 'type': 'color', 'nullable': True, 'path': ['timeColor'], 'value': None},
        {'key': 'weekdayBar.show', 'type': 'bool', 'path': ['weekdayBar', 'show'], 'value': True},
        {'key': 'weekdayBar.weekendDays', 'type': 'days', 'path': ['weekdayBar', 'weekendDays'], 'value': list(days)},
    ]}


def test_model():
    layout = model.normalize_document({'name': 'Luft', 'duration': 5, 'background': '#800000', 'regions': [
        {'id': 'text', 'type': 'text', 'entity': 'sensor.co2', 'box': [0, 0, 52, 16]},
        {'id': 'bar', 'type': 'bar', 'entity': 'sensor.co2', 'box': [0, 15, 52, 1], 'max': 2000},
    ]})
    payload = model.build_payload(layout, lambda _: ('1210', 'ppm'))
    assert payload['durationMs'] == 5000
    assert payload['layout']['regions'][0]['text'] == '1210 ppm'
    def reading_text(settings, reading=('1210.25', 'ppm')):
        region = layout['regions'][0] | {'text': 'Wert', 'decimals': 1} | settings
        normalized = model.normalize_document(layout | {'regions': [region]})
        return model.build_payload(normalized, lambda _: reading)['layout']['regions'][0]['text']

    assert reading_text({'unit_space': False}) == 'Wert 1210.3ppm'
    assert reading_text({'unit_source': 'custom', 'unit_text': ' °C '}) == 'Wert 1210.3 °C'
    assert reading_text({'unit_source': 'custom', 'unit_text': 'W', 'unit_space': False}, ('20', '')) == 'Wert 20.0W'
    assert reading_text({'unit_source': 'custom'}) == 'Wert 1210.3'
    assert reading_text({'unit_source': 'custom', 'unit_text': '°C', 'show_unit': False}) == 'Wert 1210.3'
    assert reading_text({'unit_source': 'custom', 'unit_text': '°C'}, None) == '—'
    assert payload['layout']['regions'][1]['progress'] == 61
    assert len(model.build_payload(layout, lambda _: ('unavailable', 'ppm'))['layout']['regions']) == 1
    assert model.build_payload(layout, lambda _: None)['layout']['regions'][0]['text'] == '—'
    assert model.format_entity_number('615.0', 0) == '615'
    assert model.format_entity_number('1.005', 2) == '1.01'
    assert model.format_entity_number('-1.005', 2) == '-1.01'
    assert model.format_entity_number('-0.0001', 2) == '0.00'
    assert model.format_entity_number('3.45e-3', 5) == '0.00345'
    assert model.format_entity_number('locked', 2) == 'locked'
    assert model.format_entity_number('615.0', None) == '615.0'
    for box in ([51, 0, 2, 1], [1, 0, False, 4], [0, 0, 0, 1]):
        bad = deepcopy(layout)
        bad['regions'][0]['box'] = box
        try:
            model.normalize_document(bad)
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError(box)
    return layout


async def test_runtime(layout):
    layout = deepcopy(layout)
    layout['regions'][0]['rule'] = {'operator': 'above', 'threshold': '1200', 'action': 'color', 'value': '#FF5533'}
    states = {'sensor.co2': SimpleNamespace(state='930', attributes={'unit_of_measurement': 'ppm'})}
    hass = SimpleNamespace(states=states)
    clock = Clock()
    entry = SimpleNamespace(entry_id='clock', data={'uid': clock.uid})
    app = runtime.ClockRuntime(hass, entry, clock)
    app._active_app(SimpleNamespace(payload='Time'))
    assert app.get_state()['active'] == 'Time'
    saved = await app.async_save(layout)
    key = saved['key']
    assert not clock.apps
    await app.async_test(layout)
    assert clock.notifications[-1]['wakeup'] and clock.notifications[-1]['durationMs'] == 5000
    assert not clock.apps
    first = await app.async_publish(key, 1)
    assert first['record']['published']['name'] == 'Luft'
    assert clock.apps[key]['layout']['regions'][0]['text'] == '930 ppm'
    assert clock.apps[key]['layout']['regions'][0]['color'] == '#FFFFFF'
    draft = deepcopy(layout)
    draft['background'] = '#FFFFFF'
    draft['regions'][0]['decimals'] = 2
    changed = await app.async_save(draft, key, 2)
    states['sensor.co2'].state = '1210'
    await app._sync()
    assert clock.apps[key]['layout']['regions'][0]['text'] == '1210 ppm'
    assert clock.apps[key]['layout']['regions'][0]['color'] == '#FF5533'
    assert clock.apps[key]['layout']['backgroundColor'] == '#800000'
    try:
        await app.async_save(draft, key, 2)
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('overwrote a newer revision')
    clock.apps.clear()
    await app._sync()
    assert clock.apps[key]['layout']['backgroundColor'] == '#800000'
    assert app.get_state()['diagnostics']['history'][0]['restored'] == 1
    clock.error = AwtrixError('rejected', 'invalid', status=422)
    try:
        await app.async_publish(key, changed['record']['revision'])
    except AwtrixError:
        pass
    assert 'operation' not in app.records[key]
    clock.error = AwtrixError('offline', 'timeout')
    try:
        await app.async_publish(key, changed['record']['revision'])
    except AwtrixError:
        pass
    assert Store.data['apps'][key]['operation'] == 'publish'
    clock.error = None
    final = await app.async_publish(key, 3)
    assert clock.apps[key]['layout']['backgroundColor'] == '#FFFFFF'
    assert clock.apps[key]['layout']['regions'][0]['text'] == '1210.00 ppm'
    clock.uid = 'fedcba987654'
    try:
        await app.async_delete(key, final['record']['revision'])
    except AwtrixError as err:
        assert err.code == 'wrong_device'
    else:
        raise AssertionError('deleted an app on a different clock')
    clock.uid = entry.data['uid']
    try:
        await app.async_delete(key, final['record']['revision'], draft_only=True)
    except runtime.RevisionConflict:
        assert key in clock.apps
    else:
        raise AssertionError('deleted a published app from the draft list')
    standalone = await app.async_save(layout)
    await app.async_delete(standalone['key'], standalone['record']['revision'], draft_only=True)
    assert standalone['key'] not in app.records
    await app.async_delete(key, 4)
    assert not clock.apps and not Store.data['apps']


class RotationClock(Clock):
    def __init__(self):
        super().__init__()
        self.settings = {'autoTransition': True, 'brightness': 128, 'appDurationMs': 7000, 'transitionEffect': 'Fade',
                         'transitionDurationMs': 1000}
        self.active = 'Time'
        self.power = True
        self.order = ['Time', 'background', 'Date', 'Time', 'future']
        self.disabled = ['Status', 'reserved-hidden']
        self.reject_switch = False

    def rows(self):
        installed = {'Time': 'builtin', 'Date': 'builtin', 'Status': 'builtin', 'CO2': 'pushed', 'background': 'script'}
        slots = [(name, slot) for slot, name in enumerate(self.order)]
        slots += [(name, None) for name in [*installed, *self.disabled] if name not in self.order]
        return [{'name': name, 'slot': slot, 'present': name in installed, 'origin': installed.get(name),
                 'headless': name == 'background', 'enabled': name not in self.disabled,
                 'inLoop': name in installed and name not in self.disabled and name != 'background'}
                for name, slot in slots]

    async def request(self, method, path, payload=None):
        if method == 'GET' and path == 'device':
            return {'uid': self.uid, 'version': '1.2.3', 'matrixPower': self.power}
        if method == 'PATCH' and path == 'display':
            self.power = payload['power']
            return {'ok': True}
        if method == 'GET' and path == 'apps':
            return self.rows()
        if method == 'GET' and path == 'settings':
            return self.settings.copy()
        if method == 'PATCH' and path == 'settings':
            self.settings.update(payload)
            return self.settings.copy()
        if method == 'PUT' and path == 'apps/order':
            self.order = payload['order']
            self.disabled = payload['disabled']
            return {'ok': True}
        if method == 'PUT' and path == 'apps/active':
            if self.reject_switch:
                raise AwtrixError('rejected', 'app switched off concurrently', status=404)
            self.active = payload['name']
            return {'ok': True}
        if method == 'PUT' and path.endswith('/enabled'):
            key = path.split('/')[1]
            if payload:
                self.disabled.remove(key)
            elif key not in self.disabled:
                self.disabled.append(key)
            return {'ok': True}
        return await super().request(method, path, payload)


async def test_rotation():
    clock = RotationClock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='rotation', data={'uid': clock.uid}), clock)
    first = ['Time', 'Date', 'Time', 'CO2']
    proposed = ['CO2', 'Time', 'Date', 'Time']
    after = await app.async_reorder(first, proposed)
    assert clock.order == ['CO2', 'background', 'Time', 'Date', 'future', 'Time']
    assert clock.disabled == ['Status', 'reserved-hidden']
    assert [r['name'] for r in after['inventory'] if r['editable'] and r['inLoop']] == proposed
    try:
        await app.async_reorder(first, proposed)
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('overwrote a changed device order')
    try:
        await app.async_reorder(proposed, ['Time', 'CO2', 'Status', 'Time'])
    except rotation.InvalidRotation:
        pass
    else:
        raise AssertionError('accepted an incomplete order')
    await app.async_set_visibility('Date', False)
    assert 'Date' in clock.disabled and 'Date' in clock.order and 'reserved-hidden' in clock.disabled
    await app.async_set_visibility('Date', True)
    assert 'Date' not in clock.disabled and 'Date' in clock.order
    await app.async_show_app('CO2', fix=True)
    assert clock.active == 'CO2' and clock.settings['autoTransition'] is False
    await app.async_show_app('time', fix=False)
    assert clock.active == 'Time' and clock.settings['autoTransition'] is True
    assert runtime._resolve_name('Living room CO₂', {'tc2-a': 'Living room CO₂'}, 'App') == 'tc2-a'
    for invalid in (None, "Luft"):
        try:
            runtime._resolve_name(invalid, {"one": "Luft", "two": "Luft"}, "App")
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError("accepted a missing or ambiguous automation reference")
    clock.reject_switch = True
    try:
        await app.async_show_app('CO2', fix=True)
    except AwtrixError:
        pass
    assert clock.settings['autoTransition'] is True
    clock.reject_switch = False
    await app.async_show_app('CO2', fix=True)
    await app.async_resume_rotation()
    assert clock.settings['autoTransition'] is True and clock.active == 'CO2'
    await app.async_edit_timing({'appDurationMs': 8325, 'transitionEffect': 'Slide'})
    assert clock.settings['appDurationMs'] == 8325 and clock.settings['transitionDurationMs'] == 1000
    assert clock.settings['transitionEffect'] == 'Slide'
    try:
        await app.async_edit_timing({'brightness': 10})
    except rotation.InvalidRotation:
        pass
    else:
        raise AssertionError('changed a setting outside rotation')

    start = datetime.now(timezone.utc)
    date_rule = {'id': 'day', 'kind': 'app', 'app': 'Date', 'days': [(start.weekday() + 1) % 7],
                 'at': '10:00', 'until': '11:00'}
    app.plan['rules'] = [date_rule]
    await app._apply_plan(start)
    hidden = [row for row in app.get_state()['inventory'] if row['scheduledHidden']]
    assert [row['name'] for row in hidden] == ['Date'] and not hidden[0]['inLoop']
    after = await app.async_reorder(proposed, first)
    assert [row['name'] for row in after['inventory'] if row['inLoop'] or row['scheduledHidden']] == first
    assert 'Date' in clock.disabled and 'reserved-hidden' in clock.disabled


async def test_native_indicators():
    class IndicatorClock(Clock):
        def __init__(self):
            super().__init__()
            self.indicator_writes = []
            self.indicators = [
                {'on': False, 'color': '#000000', 'blinkMs': 0, 'fadeMs': 0},
                {'on': True, 'color': '#00FF00', 'blinkMs': 250, 'fadeMs': 0},
                {'on': False, 'color': '#FFFFFF', 'blinkMs': 0, 'fadeMs': 800},
            ]

        async def request(self, method, path, payload=None):
            if method == 'GET' and path == 'device':
                return {'uid': self.uid, 'indicators': deepcopy(self.indicators)}
            if method == 'PUT' and path.startswith('indicators/'):
                self.indicator_writes.append((path, payload))
                row = self.indicators[int(path[-1]) - 1]
                row.update(on=bool(payload['color']), color=payload['color'] or row['color'],
                           blinkMs=payload['blinkMs'], fadeMs=payload['fadeMs'])
                return {'ok': True}
            return await super().request(method, path, payload)

    clock = IndicatorClock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='indicator', data={'uid': clock.uid}), clock)
    await app._read_clock()
    initial = app.get_state()['indicators']
    assert len(initial) == 3 and initial[1]['on'] and initial[2]['fadeMs'] == 800
    state = await app.async_edit_indicator({'indicator': 1, 'power': True, 'color': '#aa44ff', 'effect': 'fade', 'period': 1300})
    assert state['indicators'][0] == {'on': True, 'color': '#AA44FF', 'blinkMs': 0, 'fadeMs': 1300}
    assert state['indicators'][1:] == initial[1:]
    state = await app.async_edit_indicator({'indicator': 1, 'power': False})
    assert state['indicators'][0] == {'on': False, 'color': '#AA44FF', 'blinkMs': 0, 'fadeMs': 1300}
    for fields in (
        {'indicator': 4, 'power': True}, {'indicator': 1, 'power': True, 'color': '#000000'},
        {'indicator': 1, 'power': True, 'effect': 'gradient'}, {'indicator': 1, 'power': True, 'period': 65536},
    ):
        try:
            await app.async_edit_indicator(fields)
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError('accepted invalid indicator fields')
    co2 = SimpleNamespace(state='600', attributes={})
    mute = SimpleNamespace(state='off', attributes={})
    app.hass.states.update({'sensor.co2': co2, 'input_boolean.mute_indicator': mute})
    rule = {'entity': 'sensor.co2', 'operator': 'at_least', 'threshold': '400', 'power': True,
            'effect': 'blink', 'period': 800, 'color': '#FFFFFF', 'gradient': {'enabled': True, 'stops': [
                {'value': 1200, 'color': '#FF0000'}, {'value': 400, 'color': '#00FF00'},
                {'value': 800, 'color': '#FFFF00'},
            ]}}
    override = {'entity': 'input_boolean.mute_indicator', 'operator': 'equals', 'threshold': 'on', 'power': False}
    app.plan = schedule.normalize_plan(schedule.default_plan() | {'indicators': {
        '1': {'enabled': True, 'rules': [override, rule]},
        '3': {'enabled': False, 'rules': [rule]},
    }})
    await app._sync()
    state = app.get_state()
    assert state['indicator_matches'] == {'1': 2}
    assert state['indicators'][0] == {'on': True, 'color': '#80FF00', 'blinkMs': 800, 'fadeMs': 0}
    assert state['indicators'][1:] == initial[1:]
    previous = len(clock.indicator_writes)
    await app._sync()
    assert len(clock.indicator_writes) == previous, 'identical readings must not cause indicator writes'
    co2.state = '1000'
    await app._sync()
    assert app.get_state()['indicators'][0]['color'] == '#FF8000'
    mute.state = 'on'
    await app._sync()
    assert app.get_state()['indicator_matches'] == {'1': 1} and not clock.indicators[0]['on']
    mute.state, co2.state = 'off', 'unavailable'
    await app._sync()
    assert app.get_state()['indicator_matches'] == {'1': None} and not clock.indicators[0]['on']
    try:
        await app.async_edit_indicator({'indicator': 1, 'power': True})
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('automatic indicators must have one owner')


async def test_schedule():
    def at(day, hour, minute=0):
        return datetime(2026, 11, day, hour, minute, tzinfo=timezone.utc)

    plan = {'sensor': {'entity': 'sensor.lux', 'full_lux': 300, 'min': 8, 'max': 100}, 'rules': [
        {'id': 'overnight', 'kind': 'app', 'app': 'Date', 'days': [4], 'at': '22:00', 'until': '06:00'},
        {'id': 'dark', 'kind': 'power', 'value': False, 'days': [4], 'at': '22:00'},
        {'id': 'light', 'kind': 'power', 'value': True, 'days': [5], 'at': '07:00'},
        {'id': 'evening', 'kind': 'brightness', 'value': 20, 'days': [4], 'at': '22:00'},
        {'id': 'day', 'kind': 'brightness', 'value': 'sensor', 'days': [5], 'at': '07:00'},
    ]}
    plan = schedule.normalize_plan(plan)
    # 27 November is Friday, the overnight window belongs to the start day.
    assert schedule.due_changes(plan['rules'], at(27, 21, 59))['app/Date'][1] is False
    assert schedule.due_changes(plan['rules'], at(27, 22))['app/Date'][1] is True
    assert schedule.due_changes(plan['rules'], at(28, 2))['app/Date'][1] is True
    assert schedule.due_changes(plan['rules'], at(28, 6))['app/Date'][1] is False
    assert schedule.sensor_target('150', plan['sensor']) == 138
    assert schedule.sensor_target('unavailable', plan['sensor']) is None
    window = schedule.normalize_plan({**plan, 'rules': [{
        'id': 'overnight-off', 'kind': 'power', 'value': False, 'days': [4], 'at': '22:00', 'until': '06:00',
    }]})['rules']
    assert schedule.due_changes(window, at(27, 21, 59))['power'][1] is True
    assert schedule.due_changes(window, at(27, 22))['power'][1] is False
    assert schedule.due_changes(window, at(28, 5, 59))['power'][1] is False
    assert schedule.due_changes(window, at(28, 6))['power'][1] is True
    next_rule = window[0] | {'id': 'sat', 'days': [5], 'at': '06:00', 'until': '07:00'}
    assert schedule.due_changes(window + [next_rule], at(28, 6))['power'][1] is False
    assert schedule.due_changes(window + [next_rule], at(28, 7))['power'][1] is True
    overlap = next_rule | {'id': 'overlap', 'days': [4], 'at': '23:00', 'until': '02:00', 'value': True}
    target = schedule.weekly_targets(window + [overlap], at(28, 2))['power']
    assert (target['rule'], target['phase'], target['value']) == ('overnight-off', 'start', False)
    assert schedule.due_changes(window + [overlap], at(28, 2))['power'] == (target['marker'], False)
    assert schedule.normalize_plan(plan) == plan
    rules = [plan['rules'][0] | {'id': f'window-{index}'} for index in range(schedule.MAX_WEEKLY_RULES + 1)]
    assert schedule.normalize_plan(plan | {'rules': rules[:-1]})['rules'] == rules[:-1]
    try:
        schedule.normalize_plan(plan | {'rules': rules})
    except schedule.InvalidSchedule as error:
        assert str(schedule.MAX_WEEKLY_RULES) in str(error)
    else:
        raise AssertionError('accepted a weekly schedule above the rule limit')

    clock = RotationClock()
    states = {'sensor.lux': SimpleNamespace(state='150', attributes={'unit_of_measurement': 'lx'})}
    app = runtime.ClockRuntime(SimpleNamespace(states=states), SimpleNamespace(entry_id='schedule', data={'uid': clock.uid}), clock)
    app.plan = plan
    await app._read_clock()
    await app._read_inventory()
    await app._read_settings()
    await app._apply_plan(at(27, 22))
    assert not clock.power and 'Date' not in clock.disabled and clock.settings['brightness'] == 51

    await app.async_edit_display({'power': True})
    await app.async_edit_display({'brightness': 42})
    await app._apply_plan(at(28, 2))
    assert clock.power and clock.settings['brightness'] == 107

    # A reconnect after both morning events evaluates the current effective plan.
    await app._apply_plan(at(28, 8))
    assert 'Date' in clock.disabled and clock.power and app.get_state()['display']['mode'] == 'sensor'
    assert clock.settings['brightness'] == 138
    states['sensor.lux'].state = '300'
    await app._apply_plan(at(28, 9))
    assert clock.settings['brightness'] == 255
    clock.settings['brightness'] = 77
    await app._read_settings()
    await app._apply_plan(at(28, 10))
    assert clock.settings['brightness'] == 77 and app.get_state()['display']['mode'] == 'fixed'
    assert Store.data['brightness_mode'] == 'fixed'

    bad = deepcopy(plan)
    bad['rules'].append({'id': 'second-dark', 'kind': 'power', 'value': True, 'days': [4], 'at': '22:00'})
    try:
        schedule.normalize_plan(bad)
    except schedule.InvalidSchedule:
        pass
    else:
        raise AssertionError('accepted conflicting rules for the same clock control')


def zurich_zone():
    try:
        return ZoneInfo('Europe/Zurich')
    except ZoneInfoNotFoundError:
        # Windows Python has no system IANA database. Use the modern CET/CEST rule
        # from a minimal TZif file so the tests still exercise standard ZoneInfo.
        header = b'TZif2' + bytes(15) + pack('>6i', 0, 0, 0, 0, 1, 4)
        standard = pack('>iBB', 3600, 0, 0) + b'CET\0'
        rules = b'\nCET-1CEST,M3.5.0,M10.5.0/3\n'
        return ZoneInfo.from_file(BytesIO((header + standard) * 2 + rules), key='Europe/Zurich')


async def test_schedule_clock_changes():
    zone = zurich_zone()

    def at(month, day, hour, minute=0, *, fold=0):
        return datetime(2026, month, day, hour, minute, tzinfo=zone, fold=fold)

    window = {'id': 'dark', 'kind': 'power', 'value': False, 'days': [6], 'at': '02:30', 'until': '03:15'}
    rules = [window]
    assert not schedule.within_windows(rules, at(3, 29, 1, 59))
    assert schedule.next_window_start(rules, at(3, 29, 1, 59)) == '2026-03-29T03:00:00+02:00'
    assert schedule.within_windows(rules, at(3, 29, 3))
    assert not schedule.within_windows(rules, at(3, 29, 3, 15))
    assert schedule.weekly_targets(rules, at(3, 29, 3))['power']['phase'] == 'start'
    assert schedule.weekly_targets(rules, at(3, 29, 3, 15))['power']['phase'] == 'end'
    assert schedule.due_changes(rules, at(3, 29, 3, 30))['power'][1] is True

    clock = RotationClock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='summer', data={'uid': clock.uid}), clock)
    app.plan['rules'] = rules
    await app._read_clock()
    await app._apply_plan(at(3, 29, 3))
    assert clock.power is False
    await app._apply_plan(at(3, 29, 3, 15))
    assert clock.power is True
    # A reset of the weekly evaluator also recovers from the previously applied bad start.
    clock.power = False
    app._applied['power'] = '2026-03-29T01:30:00+00:00 legacy marker'
    await app._read_clock()
    await app._apply_plan(at(3, 29, 4))
    assert clock.power is True

    collapsed = [window | {'at': '02:15', 'until': '02:45'}]
    assert not schedule.within_windows(collapsed, at(3, 29, 3))
    assert schedule.due_changes(collapsed, at(4, 5, 2, 14))['power'][1] is True
    assert schedule.next_window_start(collapsed, at(3, 22, 3)) == '2026-04-05T02:15:00+02:00'
    ending_in_gap = [window | {'days': [5], 'at': '22:00', 'until': '02:30'}]
    assert schedule.within_windows(ending_in_gap, at(3, 29, 1, 59))
    assert not schedule.within_windows(ending_in_gap, at(3, 29, 3))
    assert schedule.due_changes(ending_in_gap, at(3, 29, 3))['power'][1] is True

    later = window | {'id': 'a-later', 'at': '02:45', 'until': '03:05', 'value': True}
    for order in ([window, later], [later, window]):
        assert schedule.due_changes(order, at(3, 29, 3))['power'][1] is True
        target = schedule.weekly_targets(order, at(3, 29, 3, 5))['power']
        assert (target['rule'], target['phase'], target['value']) == ('dark', 'start', False)
        assert schedule.due_changes(order, at(3, 29, 3, 15))['power'][1] is True

    points = [{'id': f'point-{value}', 'kind': 'brightness', 'at': hour, 'value': value, 'days': [6]}
              for hour, value in [('02:15', 20), ('02:45', 45), ('03:00', 60)]]
    previous_point = schedule.due_changes(points[:2], at(3, 29, 1, 59))['brightness']
    assert previous_point[0].startswith('2026-03-22T01:45:00+00:00') and previous_point[1] == 45
    spring_point = schedule.due_changes(points[:2], at(3, 29, 3))['brightness']
    assert spring_point[0].startswith('2026-03-29T01:00:00+00:00') and spring_point[1] == 45
    assert schedule.due_changes(points, at(3, 29, 3))['brightness'][1] == 60
    first_point = schedule.due_changes(points[:2], at(10, 25, 2, 45))['brightness']
    assert first_point[0].startswith('2026-10-25T00:45:00+00:00') and first_point[1] == 45
    assert schedule.due_changes(points[:2], at(10, 25, 2, 45, fold=1))['brightness'] == first_point

    repeated = [window | {'at': '02:15', 'until': '02:45'}]
    assert schedule.next_window_start(repeated, at(10, 25, 2)) == '2026-10-25T02:15:00+02:00'
    assert not schedule.within_windows(repeated, at(10, 25, 2, 14))
    assert schedule.within_windows(repeated, at(10, 25, 2, 15))
    assert schedule.within_windows(repeated, at(10, 25, 2, 45))
    assert schedule.within_windows(repeated, at(10, 25, 2, 10, fold=1))
    assert not schedule.within_windows(repeated, at(10, 25, 2, 45, fold=1))
    assert schedule.due_changes(repeated, at(10, 25, 2, 45, fold=1))['power'][1] is True

    overnight_app = {'id': 'after-dark', 'kind': 'app', 'app': 'Time', 'days': [5], 'at': '22:00', 'until': '02:30'}
    assert schedule.due_changes([overnight_app], at(10, 25, 2, 30))['app/Time'][1] is True
    assert schedule.due_changes([overnight_app], at(10, 25, 2, 30, fold=1))['app/Time'][1] is False


async def test_app_visibility_conditions():
    class TestClock(RotationClock):
        async def request(self, method, path, payload=None):
            if method == 'PUT' and path == 'apps/Date/enabled':
                assert Store.data['schedule_visibility']['Date'] is app._schedule_visibility['Date']
            return await super().request(method, path, payload)

    clock = TestClock()
    co2 = SimpleNamespace(state='1199', attributes={})
    occupied = SimpleNamespace(state='on', attributes={})
    states = {'sensor.co2': co2, 'binary_sensor.occupied': occupied}
    app = runtime.ClockRuntime(SimpleNamespace(states=states),
                               SimpleNamespace(entry_id='visibility', data={'uid': clock.uid}), clock)
    app._entity_changed = lambda _: None
    now = datetime.now(timezone.utc)
    await app._read_clock()
    await app._read_inventory()
    await app._read_settings()
    all_rule = {'app': 'Date', 'mode': 'show_when', 'match': 'all', 'conditions': [
        {'entity': 'sensor.co2', 'operator': 'above', 'threshold': '1200'},
        {'entity': 'binary_sensor.occupied', 'operator': 'equals', 'threshold': 'on'},
    ]}
    plan = schedule.default_plan() | {'visibility_rules': [all_rule]}
    await app.async_save_plan(plan, 0)
    normal_save = app.store.async_save

    async def reject_save(_data):
        raise OSError('simulated disk failure')

    app.store.async_save = reject_save
    try:
        await app._apply_plan(now)
    except OSError:
        assert 'Date' not in clock.disabled and not app._schedule_visibility
    else:
        raise AssertionError('changed app visibility without persisting its manual state')
    finally:
        app.store.async_save = normal_save
    await app._apply_plan(now)
    row = next(item for item in app.get_state()['inventory'] if item['name'] == 'Date')
    assert row['ruleHidden'] and row['manualEnabled'] and not row['inLoop'] and not row['ruleUnavailable']
    assert 'Date' in [item['name'] for item in rotation.rotation_rows(app._rotation_inventory())]

    # The setting is compared to manual intent even when the app is currently disabled by a rule.
    try:
        await app.async_set_visibility('Date', False, expected=False)
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('accepted an out-of-date manual visibility preference')
    await app.async_set_visibility('Date', False, expected=True)
    co2.state = '1210'
    await app._apply_plan(now)
    assert 'Date' in clock.disabled
    await app.async_set_visibility('Date', True, expected=False)
    assert 'Date' not in clock.disabled

    co2.state = 'unavailable'
    await app._apply_plan(now)
    row = next(item for item in app.get_state()['inventory'] if item['name'] == 'Date')
    assert row['ruleHidden'] and row['ruleUnavailable']
    read = lambda entity: (states[entity].state, '')
    assert schedule.visibility_target(all_rule | {'mode': 'hide_when'}, read, now) == (True, True)
    assert schedule.visibility_target(all_rule | {'match': 'any'}, read, now) == (True, False)
    occupy_off = all_rule | {'match': 'any', 'mode': 'hide_when'}
    assert schedule.visibility_target(occupy_off, read, now) == (False, False)

    # A weekly window still gates a conditional app, and legacy callers can save time settings.
    scheduled = {'id': 'next-day', 'kind': 'app', 'app': 'Date', 'days': [(now.weekday() + 1) % 7],
                 'at': '08:00', 'until': '09:00'}
    legacy = {key: value for key, value in plan.items() if key != 'visibility_rules'}
    await app.async_save_plan(legacy | {'rules': [scheduled]}, 1)
    assert app.plan['visibility_rules'] == [all_rule]
    co2.state = '1301'
    await app._apply_plan(now)
    row = next(item for item in app.get_state()['inventory'] if item['name'] == 'Date')
    assert row['scheduledHidden'] and not row['ruleHidden'] and row['manualEnabled']
    inside = (now + timedelta(days=1)).replace(hour=8, minute=30)
    await app._apply_plan(inside)
    assert 'Date' not in clock.disabled
    co2.state = '1199'
    await app._apply_plan(inside)
    assert 'Date' in clock.disabled

    # Dropping both filters returns the stored manual preference and clears its snapshot.
    await app.async_save_plan(schedule.default_plan(), 2)
    await app._apply_plan(now)
    assert 'Date' not in clock.disabled and 'Date' not in app._schedule_visibility
    for bad in (all_rule | {'conditions': []}, all_rule | {'app': 'invalid/app'},
                all_rule | {'conditions': [{'entity': 'sensor.co2', 'operator': 'above', 'threshold': 'oops'}]}):
        try:
            schedule.normalize_plan(plan | {'visibility_rules': [bad]})
        except schedule.InvalidSchedule:
            pass
        else:
            raise AssertionError('accepted an invalid app visibility rule')


async def test_rotation_on_entity_date():
    clock = RotationClock()
    clock.disabled.append("Date")
    original_order = clock.order.copy()
    game = SimpleNamespace(state="2027-01-09T14:30:00+00:00", attributes={"device_class": "timestamp"})
    condition = {"entity": "sensor.next_game", "operator": "is_today"}
    rule = {"app": "Date", "mode": "show_when", "match": "all", "conditions": [condition]}
    entry = SimpleNamespace(entry_id="date-visibility", data={"uid": clock.uid},
                            async_create_background_task=lambda _hass, coro, _name: asyncio.create_task(coro))
    app = runtime.ClockRuntime(SimpleNamespace(states={condition["entity"]: game}), entry, clock)
    app._entity_changed = lambda _: None
    local_zone = timezone(timedelta(hours=1))
    utc_now = datetime(2027, 1, 8, 22, 59, 59, tzinfo=timezone.utc)

    class DateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return utc_now.astimezone(tz)

    async def refresh():
        app._tick(None)
        await app._refresh_task
        return next(row for row in app.get_state()["inventory"] if row["name"] == "Date")

    with patch.object(runtime, "datetime", DateTime), patch.object(
        runtime.dt_util, "as_local", side_effect=lambda instant: instant.astimezone(local_zone)
    ):
        await app.async_save_plan(schedule.default_plan() | {"visibility_rules": [rule]}, 0)
        assert Store.data["plan"]["visibility_rules"] == [rule]
        row = await refresh()
        assert not row["manualEnabled"] and not row["inLoop"]

        # Keep the app out until midnight even after enabling it manually.
        await app.async_set_visibility("Date", True, expected=False)
        row = await refresh()
        assert row["manualEnabled"] and row["ruleHidden"] and not row["inLoop"]
        utc_now += timedelta(seconds=1)
        row = await refresh()
        assert row["manualEnabled"] and row["inLoop"] and not row["ruleHidden"]
        assert clock.active == "Time" and clock.order == original_order
        await app.async_set_visibility("Date", False, expected=True)
        row = await refresh()
        assert not row["manualEnabled"] and not row["inLoop"]
        await app.async_set_visibility("Date", True, expected=False)

        utc_now += timedelta(days=1, seconds=-1)
        assert (await refresh())["inLoop"]
        utc_now += timedelta(seconds=1)
        row = await refresh()
        assert row["manualEnabled"] and row["ruleHidden"] and not row["inLoop"]
        assert not row["ruleUnavailable"]
        game.state = "unavailable"
        row = await refresh()
        assert row["ruleUnavailable"] and not row["inLoop"]

    local_day = datetime(2027, 1, 9, 12, tzinfo=local_zone)
    for reading, result in (
        ("2027-01-09", (True, False)),
        ("2027-01-09T14:30:00", (True, False)),
        ("2027-01-08T23:15:00Z", (True, False)),
        ("2027-01-09T23:15:00Z", (False, False)),
        ("2027-01-99", (False, True)),
        ("not a date", (False, True)),
    ):
        assert schedule.visibility_target(rule, lambda _: (reading, ""), local_day) == result
    assert schedule.visibility_target(rule, lambda _: None, local_day) == (False, True)
    print("PASS app rotation by local calendar date, midnight changes and manual visibility")


async def test_duration_and_warnings(layout):
    warnings = import_module('tc002_control_center.warnings')
    state = SimpleNamespace(state='1234', attributes={'unit_of_measurement': 'ppm'})
    clock = Clock()
    app = runtime.ClockRuntime(SimpleNamespace(states={'sensor.co2': state}),
                               SimpleNamespace(entry_id='new', data={'uid': clock.uid}), clock)
    app._warning_tick = lambda _: None
    key = (await app.async_save(layout))['key']
    await app.async_publish(key, 1)
    await app.async_save(layout | {'duration': 19, 'background': '#008800'}, key, 2)
    await app.async_set_app_duration(key, 3, 8)
    assert clock.apps[key]['durationMs'] == 8000
    assert clock.apps[key]['layout']['backgroundColor'] == layout['background']
    assert app.records[key]['draft']['duration'] == 19
    assert app.records[key]['draft']['background'] == '#008800'
    try:
        await app.async_set_app_duration(key, 3, 9)
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('accepted a stale app version')
    await app.async_set_app_duration(key, 4, 0)
    assert 'durationMs' not in clock.apps[key]

    raw = {'id': 'tcw-a', 'name': 'CO₂', 'entity': 'sensor.co2', 'operator': 'above', 'threshold': '1200',
           'end': 'condition', 'seconds': 15, 'enabled': True, 'wake': True, 'color': '#FFFFFF',
           'background': '#FF0000', 'font': 'matrix-chunky8x6', 'decimals': 0}
    assert warnings.condition(warnings.normalize_warning(raw), ('1200', 'ppm')) is False
    assert warnings.condition(warnings.normalize_warning(raw), ('unavailable', 'ppm')) is None
    timed = warnings.normalize_warning(raw | {'end': 'duration'})
    started = warnings.evaluate(timed, {}, ('1201', 'ppm'), 4)
    assert warnings.evaluate(timed, started, ('1201', 'ppm'), 18) == started
    assert warnings.evaluate(timed, started, ('1201', 'ppm'), 19)['ended']
    await app.async_save_warning(raw, 0)
    await app.async_save_warning(raw | {'id': 'tcw-b', 'end': 'ack', 'wake': False}, 1)
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-a'
    assert clock.notifications[-1]['layout']['regions'][0]['text'] == '1234 ppm'
    assert clock.notifications[-1]['layout']['backgroundColor'] == '#FF0000'
    assert clock.notifications[-1]['wakeup'] and not clock.notifications[-1]['stack']
    app._warning_switch_after = 0
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-b' and not clock.notifications[-1]['wakeup']
    await app.async_ack_warning('tcw-b')
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-a'
    await app.async_ack_warning('tcw-a')
    await app._update_warnings()
    assert clock.notifications[-1]['dismissed'] == 'tcw-a'
    await app._update_warnings()
    assert not app._showing_warning and Store.data['warning_states']['tcw-a']['ended']
    state.state = '1199'
    await app._update_warnings()
    assert not app._warning_states
    state.state = '1201'
    await app._update_warnings()
    assert 'tcw-a' in app._warning_states and not app._warning_states['tcw-a'].get('ended')
    await app.async_delete_warning('tcw-a', 2)
    await app.async_delete_warning('tcw-b', 3)
    await app._update_warnings()
    assert not Store.data['warnings'] and not app._showing_warning


async def test_separate_channels():
    now = datetime.now(timezone.utc)
    warnings = import_module('tc002_control_center.warnings')
    windows = [{'at': '22:00', 'until': '04:00', 'days': [4]}]
    saturday = datetime(2026, 11, 28, 2, tzinfo=timezone.utc)
    assert schedule.within_windows(windows, saturday)
    assert not schedule.within_windows(windows, saturday.replace(hour=4))
    state = SimpleNamespace(state='1234', attributes={'unit_of_measurement': 'ppm'})
    clock = Clock()
    app = runtime.ClockRuntime(SimpleNamespace(states={'sensor.co2': state}),
                               SimpleNamespace(entry_id='sound', data={'uid': clock.uid}), clock)
    app._warning_tick = lambda _: None
    raw = {'id': 'tcw-audio', 'name': 'CO₂', 'entity': 'sensor.co2', 'operator': 'above', 'threshold': '1200',
           'end': 'condition', 'seconds': 15, 'enabled': True, 'wake': False, 'color': '#FFFFFF',
           'background': '#FF0000', 'font': 'matrix-chunky8x6', 'decimals': 0, 'sound': 'bell',
           'display_timing': {'mode': 'off'}, 'sound_timing': {'mode': 'always'}}
    assert not warnings.channel_allowed(warnings.normalize_warning(raw), 'display_timing', now)
    options = await app.async_list_sounds()
    assert [option['label'] for option in options[:4]] == ['Sprachausgabe (TTS)', 'Signalton', 'Doppelton', 'Warnton']
    assert options[4:] == [
        {'name': 'bell', 'label': 'bell', 'type': 'Melodie'}, {'name': 'ding', 'label': 'ding', 'type': 'MP3'},
        {'name': 'Racer/boost', 'label': 'Racer/boost', 'type': 'MP3'},
    ]
    await app.async_save_warning(raw, 0)
    clock.alert_playing = True
    assert app.get_state()['warning_delivery']['tcw-audio'] == {'display': 'off', 'sound': 'ready'}
    await app._update_warnings()
    assert not clock.sounds and not clock.notifications
    clock.alert_playing = False
    await app._update_warnings()
    await app._update_warnings()
    assert clock.sounds == ['bell'] and not clock.notifications
    assert Store.data['warning_states']['tcw-audio']['sound_played'] == 'bell'
    assert app.get_state()['warning_delivery']['tcw-audio']['sound'] == 'played'
    state.state = '1100'
    await app._update_warnings()
    state.state = '1234'
    tomorrow = (now.weekday() + 3) % 7
    await app.async_save_warning(raw | {
        'display_timing': {'mode': 'always'},
        'sound_timing': {'mode': 'scheduled', 'windows': [{'at': '10:00', 'until': '12:00', 'days': [tomorrow]}]},
    }, 1)
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-audio' and clock.sounds == ['bell']
    delivery = app.get_state()['warning_delivery']['tcw-audio']
    assert delivery == {'display': 'showing', 'sound': 'outside'}
    muted = warnings.normalize_warning(raw | {'display_timing': {'mode': 'always'}, 'sound': ''})
    assert warnings.delivery_status(muted, {}, now, False) == {'display': 'screen_off', 'sound': 'muted'}
    await app.async_save_warning(raw | {'display_timing': {'mode': 'off'}}, 2)
    await app._update_warnings()
    assert clock.sounds == ['bell', 'bell']
    assert clock.notifications[-1] == {'dismissed': 'tcw-audio'}
    await app.async_test_sound('preset:chime')
    assert clock.sounds[-1] == warnings.TONE_PRESETS['preset:chime'][1]
    spoken = "Bitte Fenster öffnen."
    await app.async_save_warning(raw | {'sound': warnings.SPEECH, 'speech': spoken}, 3)
    await app._update_warnings()
    count = len(clock.sounds)
    await app._update_warnings()
    assert clock.sounds[-1] == spoken and len(clock.sounds) == count and count == 4
    assert app.get_state()['warning_delivery']['tcw-audio']['sound'] == 'played'
    assert warnings.sound_payload(warnings.SPEECH, spoken) == {'speech': spoken}
    try:
        warnings.normalize_warning(raw | {'sound': warnings.SPEECH, 'speech': 'ö' * 257})
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('accepted a speech message over the firmware byte limit')
    try:
        warnings.normalize_warning(raw | {'sound': 'http://elsewhere'})
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('accepted an untrusted audio URL')


async def test_display_off_and_actions():
    clock = RotationClock()
    app = runtime.ClockRuntime(
        SimpleNamespace(states={'sensor.co2': SimpleNamespace(state='1234', attributes={'unit_of_measurement': 'ppm'})}),
        SimpleNamespace(entry_id='off', data={'uid': clock.uid}), clock,
    )
    app._warning_tick = lambda _: None
    raw = {'id': 'tcw-visible', 'name': 'Nur bei Display an', 'entity': 'sensor.co2', 'operator': 'above',
           'threshold': '1200', 'end': 'condition', 'seconds': 15, 'enabled': True, 'wake': False, 'color': '#FFFFFF',
           'background': '#FF0000', 'font': 'matrix-chunky8x6', 'decimals': 0, 'sound': 'bell',
           'display_timing': {'mode': 'always'}, 'sound_timing': {'mode': 'always'}}
    clock.power = False
    await app._read_clock()
    await app.async_save_warning(raw, 0)
    await app._update_warnings()
    assert not clock.notifications and clock.sounds == ['bell']
    try:
        await app.async_test_warning(raw)
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('display off test ignored wake policy')
    await app.async_test_warning(raw | {'wake': True})
    assert clock.notifications[-1]['wakeup'] is True
    await app.async_save_warning(raw | {'id': 'tcw-wakes', 'name': 'Mit Aufwecken', 'wake': True, 'sound': ''}, 1)
    await app._update_warnings()
    assert 'name' not in clock.notifications[-1]
    app._test_allowed_after = 0
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-wakes' and clock.notifications[-1]['wakeup'] is True
    await app.async_ack_warning('Mit Aufwecken', allow_inactive=True)
    await app.async_ack_warning('tcw-wakes', allow_inactive=True)
    assert app._warning_states['tcw-wakes']['ended']
    clock.power = True
    await app._read_clock()
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-visible' and clock.notifications[-1]['wakeup'] is False
    await app.async_send_message('Waschmaschine fertig', 7, False)
    assert clock.notifications[-1] == {'text': 'Waschmaschine fertig', 'durationMs': 7000,
                                        'stack': True, 'wakeup': False}


async def test_notification_editor():
    trigger = SimpleNamespace(state='on', attributes={})
    reading = SimpleNamespace(state='21.4', attributes={'unit_of_measurement': '°C'})
    hass = SimpleNamespace(states={'binary_sensor.trigger': trigger, 'sensor.temperature': reading})
    clock = Clock()
    app = runtime.ClockRuntime(hass, SimpleNamespace(entry_id='warning-editor', data={'uid': clock.uid}), clock)
    app._warning_tick = lambda _: None
    chart_calls = []

    async def chart_series(keys):
        chart_calls.append(keys)
        return {key: {'values': [5, 10, 12, 9]} for key in keys}

    app.history.async_series = chart_series
    document = {'name': 'Layout-Titel', 'duration': 80, 'background': '#101010',
                'background_gradient': {'enabled': True, 'direction': 'horizontal', 'stops': [
                    {'value': 0, 'color': '#202020'}, {'value': 100, 'color': '#606060'},
                ]},
                'regions': [
                    {'id': 'reading', 'type': 'text', 'box': [0, 0, 40, 8], 'entity': 'sensor.temperature',
                     'rules': [{'entity': 'binary_sensor.trigger', 'operator': 'equals', 'threshold': 'on',
                                'effects': {'color': '#FFAACC'}}]},
                    {'id': 'divider', 'type': 'line', 'box': [0, 8, 52, 1], 'color': '#008888'},
                    {'id': 'chart', 'type': 'chart', 'box': [0, 9, 32, 7], 'entity': 'sensor.temperature', 'window': 60},
                    {'id': 'icon', 'type': 'icon', 'box': [44, 1, 4, 4], 'bitmap': {
                        'name': 'Punkt', 'width': 1, 'height': 1, 'pixels': [0xFFAC00],
                    }},
                ]}
    raw = {'id': 'tcw-rich', 'name': 'Eigene Anzeige', 'entity': 'binary_sensor.trigger', 'operator': 'equals',
           'threshold': 'on', 'end': 'condition', 'seconds': 15, 'enabled': True, 'wake': True,
           'sound': 'bell', 'layout_follows_trigger': False, 'layout': document}
    result = await app.async_save_warning(raw, 0)
    stored = result['warnings']['tcw-rich']['layout']
    assert stored['name'] == raw['name'] and stored['duration'] == 0 and stored['regions'][0]['entity'] == 'sensor.temperature'
    await app._update_warnings()
    notification = clock.notifications[-1]
    layers = {region['id']: region for region in notification['layout']['regions']}
    assert notification['name'] == 'tcw-rich' and notification['durationMs'] == 7000
    assert layers['reading']['text'] == '21.4 °C' and layers['reading']['color'] == '#FFAACC'
    assert layers['icon']['draw'] and layers['chart']['draw'] and layers['divider']['draw']
    assert chart_calls == [{('sensor.temperature', 60)}] and clock.sounds == ['bell']
    assert not clock.apps

    # Test the complete unsaved layout independently of the trigger, then resume the real notification.
    await app.async_test_warning({'layout': document, 'wake': False})
    assert clock.notifications[-1]['stack'] is False and clock.notifications[-1]['durationMs'] == 5000
    await app._update_warnings()
    assert 'name' not in clock.notifications[-1] and clock.sounds == ['bell']
    app._test_allowed_after = 0
    await app._update_warnings()
    assert clock.notifications[-1]['name'] == 'tcw-rich' and clock.sounds == ['bell']

    legacy = raw | {'layout_follows_trigger': True}
    old = import_module('tc002_control_center.warnings').normalize_warning(legacy)
    assert old['layout']['regions'][0]['entity'] == 'binary_sensor.trigger'
    try:
        await app.async_save_warning(raw | {'layout': {'name': 'Leer', 'regions': []}}, 1)
    except model.InvalidLayout as error:
        assert 'mindestens ein Element' in str(error) and app.warning_revision == 1
    else:
        raise AssertionError('accepted an empty visible notification')


async def test_motion_power():
    clock = RotationClock()
    now = datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    motion = SimpleNamespace(state='on', last_changed=now, attributes={})
    states = {'binary_sensor.motion': motion}
    app = runtime.ClockRuntime(SimpleNamespace(states=states),
                               SimpleNamespace(entry_id='motion', data={'uid': clock.uid}), clock)
    deadlines = []
    app._plan_motion_timeout = lambda deadline, _: deadlines.append(deadline)
    app.plan['power_control'] = {'mode': 'motion', 'entity': 'binary_sensor.motion', 'off_delay': 60}
    await app._read_clock()
    await app._apply_plan(now)
    assert clock.power and deadlines[-1] is None
    motion.state, motion.last_changed = 'off', now + timedelta(seconds=20)
    await app._apply_plan(now + timedelta(seconds=50))
    assert clock.power and deadlines[-1] == now + timedelta(seconds=80)
    motion.state, motion.last_changed = 'on', now + timedelta(seconds=55)
    await app._apply_plan(now + timedelta(seconds=56))
    assert clock.power and deadlines[-1] is None
    motion.state, motion.last_changed = 'off', now + timedelta(seconds=70)
    await app._apply_plan(now + timedelta(seconds=129))
    assert clock.power
    await app._apply_plan(now + timedelta(seconds=130))
    assert not clock.power
    plan = app.plan | {'rules': [{'id': 'blocked', 'kind': 'power', 'at': '11:00', 'until': '12:00',
                                 'value': False, 'days': [5]}]}
    app.plan = schedule.normalize_plan(plan)
    motion.state, motion.last_changed = 'on', now + timedelta(seconds=140)
    await app._apply_plan(now + timedelta(seconds=150))
    assert not clock.power
    await app._apply_plan(now + timedelta(hours=1))
    assert clock.power
    app.plan = schedule.normalize_plan(app.plan | {'rules': [], 'power_control': {'mode': 'entity', 'entity': 'binary_sensor.motion'}})
    motion.state, motion.last_changed = 'off', now + timedelta(hours=2)
    await app._apply_plan(motion.last_changed)
    assert not clock.power and deadlines[-1] is None


async def test_inputs():
    clock = RotationClock()
    clock.settings |= {'volume': 35, 'blockNavigation': False}
    ha_actions = []
    action_contexts = []
    logbook_events = []

    async def service_call(domain, service, data, *, blocking, context):
        ha_actions.append((domain, service, data, blocking))
        action_contexts.append(context)

    hass = SimpleNamespace(states={}, input_events=[], services=SimpleNamespace(async_call=service_call),
                           bus=SimpleNamespace(async_fire=lambda event, data, *, context: logbook_events.append((event, data, context))),
                           config_entries=SimpleNamespace(async_update_entry=lambda entry, *, options: setattr(entry, 'options', options)))
    entry = SimpleNamespace(entry_id='input', data={'uid': clock.uid}, options={},
                            async_create_background_task=lambda hass, coro, name: asyncio.create_task(coro))
    app = runtime.ClockRuntime(hass, entry, clock)
    app._tick = app._warning_tick = lambda _: None

    def message(handler, payload, suffix, retain=False):
        handler(SimpleNamespace(retain=retain, topic=f'prefix/{suffix}', payload=payload))

    await app.async_save_inputs({
        'left': {'action': 'toggle_entity', 'target': 'light.desk'},
        'clockwise': {'action': 'louder'},
        'knob': {'action': 'run_script', 'target': 'script.goodnight'},
    }, 0)
    assert Store.data['input_revision'] == 1
    message(app._button_input, '1', 'state/buttons/left', retain=True)
    assert not hass.input_events
    message(app._button_input, '1', 'state/buttons/left')
    message(app._button_input, '1', 'state/buttons/left')
    message(app._button_input, '0', 'state/buttons/left')
    await app._input_job
    assert ha_actions == [('light', 'toggle', {'entity_id': 'light.desk'}, True)]
    assert app.get_state()['controls']['recent'][0]['status'] == 'done'

    message(app._availability, 'online', 'availability')
    message(app._button_input, '1', 'state/buttons/knob')  # held reconnect snapshot
    message(app._button_input, '0', 'state/buttons/knob')
    message(app._button_input, '1', 'state/buttons/knob')
    message(app._button_input, '0', 'state/buttons/knob')
    message(app._knob_input, '{"turn":0}', 'event/knob')
    message(app._knob_input, '{"turn":true}', 'event/knob')
    message(app._knob_input, '{"turn":3}', 'event/knob')
    message(app._knob_input, '{"turn":-2}', 'event/knob')
    await app._input_job
    assert ha_actions[-1] == ('script', 'turn_on', {'entity_id': 'script.goodnight'}, True)
    assert clock.settings['volume'] == 50
    assert [record for _, record in hass.input_events] == [
        {'gesture': 'left', 'steps': 1}, {'gesture': 'knob', 'steps': 1},
        {'gesture': 'clockwise', 'steps': 3}, {'gesture': 'counterclockwise', 'steps': 2},
    ]
    assert [row['status'] for row in app.get_state()['controls']['recent']] == ['received', 'done', 'done', 'done']
    app._broker_status(False)
    app._broker_status(True)
    message(app._availability, 'online', 'availability', retain=True)
    message(app._button_input, '1', 'state/buttons/left')
    message(app._button_input, '0', 'state/buttons/left')
    await app._input_job
    assert hass.input_events[-1][1] == {'gesture': 'left', 'steps': 1}
    assert ha_actions[-1] == ('light', 'toggle', {'entity_id': 'light.desk'}, True)
    await app.async_save_inputs({
        'knob': {'action': 'cycle_knob'}, 'knob_hold': {'action': 'mute'},
        'clockwise': {'action': 'turn_forward'}, 'counterclockwise': {'action': 'turn_back'},
        'left_hold': {'action': 'scene', 'target': 'scene.desk'},
    }, 1)
    message(app._button_input, '1', 'state/buttons/knob')
    message(app._button_input, '0', 'state/buttons/knob')
    await app._input_job
    assert app.get_state()['controls']['rotary_mode'] == 'brightness'
    message(app._knob_input, '{"turn":2}', 'event/knob')
    message(app._knob_input, '{"turn":2}', 'event/knob')
    message(app._knob_input, '{"turn":-1}', 'event/knob')
    before = clock.settings['brightness']
    await app._input_job
    assert clock.settings['brightness'] > before
    assert any(row['status'] == 'merged' for row in app.get_state()['controls']['recent'])
    message(app._button_input, '0', 'state/buttons/left')
    message(app._button_input, '1', 'state/buttons/left')
    app._input_decoder._pressed['left'] -= 0.8
    message(app._button_input, '0', 'state/buttons/left')
    await app._input_job
    assert hass.input_events[-1][1]['gesture'] == 'left_hold'
    assert ha_actions[-1] == ('scene', 'turn_on', {'entity_id': 'scene.desk'}, True)
    assert logbook_events == [(runtime.EVENT_INPUT_ACTION, action[2], context)
                              for action, context in zip(ha_actions, action_contexts, strict=True)]
    assert len(set(action_contexts)) == len(ha_actions)
    assert (await app.async_set_input_navigation(True, False))['controls']['blocked'] is True
    assert entry.options['navigation_owned'] is True
    try:
        await app.async_set_input_navigation(False, False)
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('stale navigation change ignored')
    assert (await app.async_set_input_navigation(False, True))['controls']['blocked'] is False
    assert entry.options['navigation_owned'] is False
    try:
        await app.async_save_inputs({'right': {'action': 'toggle_entity', 'target': 'script.goodnight'}}, 1)
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('toggle accepted an unsupported domain')

    started = asyncio.Event()
    finished = asyncio.Event()
    request = clock.request

    async def slow_request(method, path, payload=None):
        if (method, path) == ('PATCH', 'settings'):
            started.set()
            await finished.wait()
        return await request(method, path, payload)

    with patch.object(clock, 'request', new=slow_request):
        command = asyncio.create_task(app.async_set_input_navigation(True, False))
        await started.wait()
        stop = asyncio.create_task(app.async_stop())
        await asyncio.sleep(0)
        assert app._stopped and not stop.done()
        finished.set()
        await command
        await stop
    assert clock.settings['blockNavigation'] is True


async def test_kitchen_timer_feedback():
    from tc002_control_center.raster_fonts import text_size

    class TimerClock(Clock):
        def __init__(self):
            super().__init__()
            self.notifications.append({"name": "external-alert"})
            self.current = "Time"
            self.selections = []
            self.readings = []

        async def request(self, method, path, payload=None):
            if (method, path) == ("PUT", "apps/active"):
                self.requests.append((method, path))
                assert payload["fast"] is True
                assert payload["name"] == "Time" or payload["name"] in self.apps
                self.current = payload["name"]
                self.selections.append(self.current)
                return {"ok": True}
            response = await super().request(method, path, payload)
            if (method, path) == ("GET", "device"):
                return response | {"currentApp": self.current, "matrixPower": True}
            if (method, path) == ("GET", "apps"):
                return response + [{"name": "Time", "origin": "builtin", "present": True, "inLoop": True}]
            if method == "PUT" and path.startswith("apps/pushed/"):
                assert payload["lifetimeExpiry"] == "remove"
                assert 1000 < payload["lifetimeMs"] < payload["durationMs"]
                self.readings.append((path.rsplit("/", 1)[-1], label(payload)))
            return response

    clock = TimerClock()
    hass = SimpleNamespace(states={}, input_events=[], config=SimpleNamespace(language="de"))
    entry = SimpleNamespace(entry_id="kitchen-timer", data={"uid": clock.uid},
                            async_create_background_task=lambda _hass, coro, _name: asyncio.create_task(coro))
    app = runtime.ClockRuntime(hass, entry, clock)
    app.input_bindings = {
        "clockwise": {"action": "timer_longer", "target": ""},
        "counterclockwise": {"action": "timer_shorter", "target": ""},
    }

    def turn(count):
        app._knob_input(SimpleNamespace(retain=False, payload=f'{{"turn":{count}}}'))

    def label(payload):
        header, reading = payload["layout"]["regions"]
        assert header["text"] == "Timer"
        assert header["box"][1] + header["box"][3] < reading["box"][1]
        assert reading["font"] == "matrix-chunky6x" and reading["scroll"] == "static"
        width, height = text_size(reading["text"], reading["font"])
        assert width <= reading["box"][2] and height <= 6
        return reading["text"]

    async def wait_reading(expected):
        async with asyncio.timeout(3):
            while not clock.readings or clock.readings[-1][1] != expected:
                await asyncio.sleep(0.005)

    for _ in range(20):
        turn(1)
    await app._input_job
    assert app.get_state()["kitchen_timer"] == {"seconds": 25 * 60, "until": None}
    assert Store.data["timed_controls"]["timer_seconds"] == 25 * 60
    assert not clock.requests
    await wait_reading("25 min")
    timer_app = clock.readings[0][0]
    assert clock.current == timer_app
    assert app.get_state()["timer_view_app"] == timer_app
    await app._read_inventory()
    assert [row["name"] for row in app.inventory] == ["Time"]
    assert not app._can_capture_app()

    turn(100)
    turn(-1)
    turn(1)
    await app._input_job
    await wait_reading("120 min")
    assert clock.readings == [(timer_app, "25 min"), (timer_app, "120 min")]
    assert clock.selections == [timer_app]
    assert all(method != "DELETE" for method, _ in clock.requests)
    assert clock.notifications == [{"name": "external-alert"}]

    with patch.object(runtime, "async_call_later", return_value=lambda: None):
        await app.async_kitchen_timer("timer_start_stop")
        assert app.get_state()["kitchen_timer"]["until"] is not None
        await wait_reading("120:00")
        turn(-15)
        await app._input_job
        assert app.get_state()["kitchen_timer"]["seconds"] == 120 * 60
        await app.async_kitchen_timer("timer_start_stop")
        await wait_reading("Stopp")
        assert clock.selections == [timer_app]
        assert all(method != "DELETE" for method, _ in clock.requests)
        await app.async_kitchen_timer("timer_start_stop")
        await app._save_timed(timer_until=datetime.now(timezone.utc).timestamp() + 1.7)
        await wait_reading("00:02")
        await wait_reading("00:01")
        await asyncio.wait_for(app._timer_view_job, 3)
    assert clock.readings[-1] == (timer_app, "00:00")
    assert {key for key, _ in clock.readings} == {timer_app}
    assert app.get_state()["kitchen_timer"]["until"] is None
    assert Store.data["timed_controls"]["timer_until"] is None
    assert [notice["name"] for notice in clock.notifications] == ["external-alert", "tc002-timer"]
    assert clock.notifications[-1]["stack"] is True
    assert label(clock.notifications[-1]) == "Fertig"
    assert clock.selections == [timer_app, "Time"]
    assert clock.current == "Time" and not clock.apps
    assert clock.requests[-2:] == [("PUT", "apps/active"), ("DELETE", f"apps/{timer_app}")]

    with patch.object(runtime, "TIMER_EDIT_SECONDS", 0.3):
        turn(-1)
        await app._input_job
        await wait_reading("119 min")
        await asyncio.wait_for(app._timer_view_job, 3)
    assert clock.current == "Time" and not clock.apps
    await app.async_stop()
    print("PASS stable kitchen timer adjustment, live countdown, alert priority and return to rotation")


async def test_diagnostics_recovery():
    diagnostics_module = import_module('tc002_control_center.diagnose')

    class RecoverableClock(RotationClock):
        offline = False

        async def request(self, method, path, payload=None):
            if self.offline and method == 'GET' and path == 'device':
                raise AwtrixError('offline', 'Test clock offline')
            return await super().request(method, path, payload)

    clock = RecoverableClock()
    hass = SimpleNamespace(states={})
    app = runtime.ClockRuntime(hass, SimpleNamespace(entry_id='diagnose', data={'uid': clock.uid}), clock)
    app._tick = app._warning_tick = lambda _: None
    app._broker_status(True)
    app._availability(SimpleNamespace(payload='online', retain=True))
    await app._sync()
    initial = app.get_state()['diagnostics']
    assert initial['connections'] == {'broker': 'connected', 'clock_mqtt': 'connected', 'http': 'connected'}
    assert initial['last_sync'] and not initial['history']

    app._broker_status(False)
    await app._sync()
    disconnected = app.get_state()['diagnostics']
    assert disconnected['connections'] == {'broker': 'offline', 'clock_mqtt': 'unknown', 'http': 'connected'}
    app._broker_status(True)
    app._availability(SimpleNamespace(payload='offline', retain=False))
    clock.offline = True
    await app._sync()
    failed = app.get_state()['diagnostics']
    assert failed['connections'] == {'broker': 'connected', 'clock_mqtt': 'offline', 'http': 'offline'}
    assert failed['history'][0]['channel'] == 'http'

    app.plan['rules'] = [{'id': 'night', 'kind': 'power', 'value': False, 'days': list(range(7)), 'at': '08:00'}]
    clock.offline = False
    app._availability(SimpleNamespace(payload='online', retain=False))
    await app._sync()
    recovered = app.get_state()['diagnostics']
    assert recovered['history'][0]['kind'] == 'reconciled'
    assert recovered['history'][0]['channels'] == ['broker', 'clock_mqtt', 'http']
    assert clock.power is False, 'did not apply the current weekly plan after reconnecting'

    rejected = AwtrixError('rejected', 'Test command denied', status=422)
    app.diagnostics.command_error('rotation_order', rejected)
    app.diagnostics.command_error('rotation_order', rejected)
    after = await app.async_sync_now()
    assert after['diagnostics']['connections']['http'] == 'connected'
    assert after['diagnostics']['history'][0]['manual']
    assert after['diagnostics']['last_rejection']['count'] == 2
    assert after['diagnostics']['last_rejection']['http_status'] == 422
    await app.async_stop()

    next_runtime = diagnostics_module.ClockDiagnostics(hass, 'diagnose')
    await next_runtime.async_start()
    assert next_runtime.state()['last_rejection']['operation'] == 'rotation_order'
    for index in range(40):
        next_runtime.add_event('test', index=index)
    assert len(next_runtime.state()['history']) == 30


async def test_layout_files(layout):
    templates = import_module('tc002_control_center.templates')
    co2 = SimpleNamespace(state='870', entity_id='sensor.co2', attributes={'unit_of_measurement': 'ppm', 'device_class': 'carbon_dioxide'})
    other = SimpleNamespace(state='600', entity_id='sensor.co2_other', attributes=co2.attributes)

    class States(dict):
        def async_all(self):
            return list(self.values())

    states = States({'sensor.co2': co2})
    clock = Clock()
    app = runtime.ClockRuntime(SimpleNamespace(states=states),
                               SimpleNamespace(entry_id='templates', data={'uid': clock.uid}), clock)
    portable = app.export_layout(layout)
    original = app.export_layout(layout, include_entities=True)
    assert len(portable['bindings']) == 1 and portable['bindings'][0]['regions'] == ['text', 'bar']
    assert 'sensor.co2' not in str(portable)
    assert original['bindings'][0]['source'] == 'sensor.co2'
    assert layout['regions'][0]['entity'] == 'sensor.co2'
    assert app.prepare_layout(portable)['choices'] == ['sensor.co2']
    states[other.entity_id] = other
    assert app.prepare_layout(portable)['choices'] == ['']
    assert app.prepare_layout(original)['choices'] == ['sensor.co2']
    assert app.prepare_layout(None, 'co2-bar')['choices'] == ['']
    imported = await app.async_import_layout(portable, [other.entity_id])
    assert imported['record']['published'] is None
    assert [region['entity'] for region in imported['record']['draft']['regions']] == [other.entity_id, other.entity_id]
    assert not clock.apps and not clock.requests
    result = await app.async_save_template(None, portable, [other.entity_id])
    key = next(key for key, item in result['templates'].items() if not item['builtin'])
    assert Store.data['templates'][key]['bindings'][0]['source'] == other.entity_id
    assert app.export_layout(None, key)['bindings'][0]['source'] == ''
    assert app.export_layout(None, key, include_entities=True)['bindings'][0]['source'] == other.entity_id
    await app.async_delete_template(key)
    assert imported['key'] in app.records and not app.templates
    invalid = deepcopy(portable)
    invalid['bindings'][0]['regions'].append('bar')
    try:
        templates.normalize_file(invalid)
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('duplicate references were accepted')


async def test_full_backup(layout):
    module = import_module('tc002_control_center.backup')
    co2 = SimpleNamespace(state='870', entity_id='sensor.co2', attributes={'unit_of_measurement': 'ppm', 'device_class': 'carbon_dioxide'})
    script = SimpleNamespace(state='off', entity_id='script.goodnight', attributes={})

    class States(dict):
        def async_all(self):
            return list(self.values())

    class BackupClock(RotationClock):
        clock_face = 'sheet'

        def rows(self):
            return [row | {'config': True} if row['name'] == 'Time' else row for row in super().rows()] + [
                {'name': key, 'origin': 'pushed', 'inLoop': True, 'enabled': True, 'present': True}
                for key in self.apps if key not in self.order
            ]

        async def request(self, method, path, payload=None):
            if path == 'apps/builtin/Time/config':
                if method == 'GET':
                    return time_config(self.clock_face)
                assert method == 'PATCH' and set(payload) == {'clockFace'}
                self.clock_face = payload['clockFace']
                return {'ok': True, 'error': None}
            return await super().request(method, path, payload)

    clock = BackupClock()
    clock.settings |= {'volume': 35, 'blockNavigation': False}
    async def executor(function, *args):
        return function(*args)

    hass = SimpleNamespace(states=States({co2.entity_id: co2, script.entity_id: script}), async_add_executor_job=executor)
    app = runtime.ClockRuntime(hass, SimpleNamespace(entry_id='backup', data={'uid': clock.uid}), clock)
    app._entity_changed = app._warning_tick = lambda _: None
    layout = deepcopy(layout)
    base = {'name': 'Off', 'width': 1, 'height': 1, 'pixels': [0x110000]}
    layout['regions'].append({'id': 'status', 'type': 'icon', 'box': [0, 0, 1, 1], 'entity': co2.entity_id,
                              'bitmap': base, 'rule': {'operator': 'above', 'threshold': '800', 'action': 'bitmap',
                                                      'value': base | {'name': 'On', 'pixels': [0xAA0000]}}})
    layout['regions'].append({'id': 'history', 'type': 'chart', 'box': [0, 9, 52, 6], 'entity': co2.entity_id, 'window': 60})
    first = await app.async_save(layout)
    original_id = first['key']
    await app.async_publish(original_id, 1)
    await app.async_save_template(layout, None, [])
    await app.async_save_inputs({'knob': {'action': 'run_script', 'target': script.entity_id}}, 0)
    raw_warning = {'id': 'tcw-backup', 'name': 'CO₂', 'entity': co2.entity_id, 'operator': 'above', 'threshold': '1200',
                   'end': 'condition', 'enabled': True, 'wake': False, 'seconds': 15, 'color': '#FFFFFF',
                   'background': '#FF0000', 'font': 'matrix-chunky8x6',
                   'unit_source': 'custom', 'unit_text': 'ppm CO₂', 'unit_space': False}
    await app.async_save_warning(raw_warning, 0)
    rich_warning = raw_warning | {'id': 'tcw-full', 'layout': {'name': 'Mehrere Ebenen', 'regions': [
        {'id': 'reading', 'type': 'text', 'entity': script.entity_id, 'box': [0, 0, 52, 8], 'rules': [
            {'entity': co2.entity_id, 'operator': 'above', 'threshold': '800', 'effects': {'color': '#FFAACC'}},
        ]}, {'id': 'divider', 'type': 'line', 'box': [0, 8, 52, 1]},
    ]}}
    await app.async_save_warning(rich_warning, 1)
    bitmap = {'name': 'Testsymbol', 'width': 2, 'height': 2, 'pixels': [0xFF0000, None, 0x00FF00, 0x0000FF]}
    icon_key = (await app.async_save_icon(bitmap))['key']
    plan = schedule.default_plan()
    plan['visibility_rules'] = [{'app': original_id, 'mode': 'show_when', 'match': 'all', 'conditions': [
        {'entity': co2.entity_id, 'operator': 'above', 'threshold': '800'},
    ]}]
    plan['indicators'] = {'3': {'enabled': True, 'rules': [
        {'entity': co2.entity_id, 'operator': 'above', 'threshold': '800', 'power': True,
         'effect': 'fade', 'period': 900, 'color': '#FF5044'},
    ]}}
    await app.async_save_plan(plan, 0)
    backup = await app.backup.async_export(True)
    portable = await app.backup.async_export(False)
    assert co2.entity_id not in str(portable) and script.entity_id not in str(portable)
    summary = await app.backup.async_preview(backup)
    assert summary['counts'] == {'apps': 1, 'published': 1, 'templates': 1, 'icons': 1,
                                 'plans': 2, 'warnings': 2, 'inputs': 1, 'builtin_configs': 1}
    assert portable['config']['native']['builtin_configs']['Time']['clockFace'] == 'sheet'
    older = deepcopy(portable)
    del older['config']['native']['builtin_configs']
    del older['config']['warnings']['tcw-backup']['layout_follows_trigger']
    assert (await app.backup.async_preview(older))['counts']['builtin_configs'] == 0
    assert portable['config']['apps'][original_id]['published']['regions'][-2]['rules'][0]['effects']['bitmap']['pixels'] == [0xAA0000]
    choices_co2 = {field['key']: field['suggestion'] for field in summary['references']}
    resolved = module.resolve_file(portable, choices_co2)
    assert resolved['plan']['visibility_rules'] == plan['visibility_rules']
    assert portable['config']['plan']['visibility_rules'][0]['conditions'][0]['entity'].startswith('tc002_backup.')
    assert resolved['plan']['indicators'] == plan['indicators']
    assert portable['config']['plan']['indicators']['3']['rules'][0]['entity'].startswith('tc002_backup.')
    restored_warning = resolved['warnings']['tcw-backup']['layout']
    assert model.build_payload(restored_warning, lambda _: ('925', 'ppm'))['layout']['regions'][0]['text'] == '925ppm CO₂'
    restored_rich = resolved['warnings']['tcw-full']
    assert len(restored_rich['layout']['regions']) == 2 and restored_rich['entity'] == co2.entity_id
    assert restored_rich['layout']['regions'][0]['entity'] == script.entity_id
    assert restored_rich['layout']['regions'][0]['rules'][0]['entity'] == co2.entity_id
    restored_icon = resolved['apps'][original_id]['published']['regions'][-2]
    assert restored_icon['entity'] == co2.entity_id and restored_icon['rules'][0]['effects']['bitmap']['pixels'] == [0xAA0000]
    restored_chart = resolved['apps'][original_id]['published']['regions'][-1]
    assert restored_chart['entity'] == co2.entity_id and restored_chart['window'] == 60
    await app.async_delete_icon(icon_key)
    choices = {field['key']: field['suggestion'] for field in summary['references']}
    assert set(choices.values()) == {co2.entity_id, script.entity_id}
    try:
        await app.backup.async_restore(backup, dict.fromkeys(choices, ''))
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('required script or sensor was silently discarded')
    extra = (await app.async_save(layout | {'name': 'Später hinzugefügt'}))['key']
    await app.async_publish(extra, 1)
    clock.settings['brightness'] = 180
    clock.clock_face = 'ring'
    clock.disabled.append('external-hidden')
    clock.order.append('external-new')
    clock.error = AwtrixError('offline', 'Interrupted transfer')
    try:
        await app.backup.async_restore(backup, choices)
    except AwtrixError:
        pass
    else:
        raise AssertionError('interrupted restore succeeded')
    assert app.backup.pending and extra in app.records and extra not in clock.apps
    assert Store.backups['tc002_control_center.backup.backup']['pending']
    same_entry = module.BackupManager(app)
    await same_entry.async_start()
    assert same_entry.state()['pending']
    try:
        await app.async_sync_now()
    except AwtrixError as err:
        assert err.code == 'restore_pending'
    else:
        raise AssertionError('regular synchronization ran during a pending restore')
    clock.error = None
    restored = await app.backup.async_resume()
    assert not restored['backup']['pending'] and restored['backup']['previous']
    assert list(app.records) == [original_id] and clock.settings['brightness'] == 128
    assert clock.clock_face == 'sheet'
    assert 'external-hidden' in clock.disabled and 'external-new' in clock.order
    assert app.warnings['tcw-backup']['layout']['regions'][0]['entity'] == co2.entity_id
    assert app.input_bindings['knob']['target'] == script.entity_id
    assert app.icons[icon_key]['pixels'] == bitmap['pixels']
    await app.backup.async_rollback()
    assert extra in clock.apps and extra in app.records and clock.settings['brightness'] == 180
    assert clock.clock_face == 'ring'
    clock.error = AwtrixError('offline', 'Interrupted overwrite')
    try:
        await app.backup.async_restore(backup, choices)
    except AwtrixError:
        pass
    clock.error = None
    await app.backup.async_rollback()
    assert not app.backup.pending and extra in clock.apps and extra in app.records
    assert module.restored_order({'order': ['Time','Time'], 'disabled': [], 'known': ['Time']},
                                 {'order': ['Time','Third'], 'disabled': ['Third']}, set()) == {
                                     'order': ['Time','Time','Third'], 'disabled': ['Third']}


def test_icon_payload():
    bitmap = {"name": "Testsymbol", "width": 2, "height": 2, "pixels": [0xFF0000, None, 0x00FF00, 0x0000FF]}
    region = {"id": "icon", "type": "icon", "box": [2, 1, 10, 6], "bitmap": bitmap}
    source = {"name": "Pixel-Test", "regions": [region]}
    normalized = model.normalize_document(source)
    assert not model.entity_ids(normalized)
    data = model.build_payload(normalized, lambda _: None)["layout"]["regions"][0]
    assert data["box"] == [2, 1, 10, 6]
    colors = {cmd[1]: set(zip(cmd[2::2], cmd[3::2])) for cmd in data["draw"]}
    assert all(cmd[0] == "pixels" for cmd in data["draw"])
    assert colors == {
        "#FF0000": {(x, y) for x in range(2, 5) for y in range(3)},
        "#00FF00": {(x, y) for x in range(2, 5) for y in range(3, 6)},
        "#0000FF": {(x, y) for x in range(5, 8) for y in range(3, 6)},
    }
    for align, expected in (("start", 0), ("center", 2), ("end", 4)):
        aligned = model.normalize_document(source | {"regions": [region | {"align": align}]})
        drawing = model.build_payload(aligned, lambda _: None)["layout"]["regions"][0]["draw"]
        assert drawing[0][2:6] == [expected, 0, expected + 1, 0]
    for align, x in (("start", 0), ("center", 3), ("end", 6)):
        for valign, y in (("start", 0), ("center", 2), ("end", 4)):
            aligned = model.normalize_document(source | {"regions": [region | {
                "box": [2, 1, 12, 10], "icon_size": 6, "align": align, "valign": valign,
            }]})
            drawing = model.build_payload(aligned, lambda _: None)["layout"]["regions"][0]["draw"]
            assert drawing[0][2:6] == [x, y, x + 1, y]
    mostly_transparent = bitmap | {"pixels": [0x000000, None, None, None]}
    black = model.normalize_document(source | {"regions": [region | {"bitmap": mostly_transparent}]})
    assert model.build_payload(black, lambda _: None)["layout"]["regions"][0]["draw"][0][1] == "#000000"
    tiny = model.normalize_document(source | {"regions": [region | {"bitmap": mostly_transparent, "box": [2, 1, 1, 1]}]})
    assert model.build_payload(tiny, lambda _: None)["layout"]["regions"][0]["id"] == "blank"
    templates = import_module('tc002_control_center.templates')
    exported = templates.from_document(normalized, lambda _: None, kind="app", include_entities=False)
    assert not exported["bindings"] and templates.apply_choices(exported, [])[1] == normalized
    aligned = model.normalize_document(source | {"regions": [region | {"align": "end", "valign": "end"}]})
    exported = templates.from_document(aligned, lambda _: None, kind="app", include_entities=False)
    restored = templates.apply_choices(exported, [])[1]["regions"][0]
    assert restored["align"] == restored["valign"] == "end"
    try:
        model.normalize_document({"name": "Zu viele", "regions": [region | {"id": f"icon{i}"} for i in range(5)]})
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError("accepted more than four bitmap icons")


def test_element_background_and_animated_icon():
    from base64 import b64decode
    from struct import unpack_from

    bitmap = {'name': 'Akku lädt', 'width': 2, 'height': 2, 'pixels': [0xFF0000, None, 0x00FF00, None]}
    icon = {'id': 'icon', 'type': 'icon', 'box': [8, 2, 12, 12], 'bitmap': bitmap,
            'icon_size': 6, 'background': '#440033'}
    text = {'id': 'tc002-bg-0', 'type': 'text', 'box': [0, 0, 52, 16], 'text': 'Text',
            'font': 'matrix-light6', 'background': '#102030'}
    bar = {'id': 'bar', 'type': 'bar', 'box': [5, 11, 10, 5], 'fixed': 50, 'background': '#202040'}
    layout = model.normalize_document({'name': 'Pixel', 'regions': [text, icon, bar]})
    solid, native_text, fixed_icon, native_bar = model.build_payload(layout, lambda _: None)['layout']['regions']
    assert solid['id'] != 'tc002-bg-0' and native_text['id'] == 'tc002-bg-0'
    assert solid['draw'] == [['rectFill', 0, 0, 52, 16, '#102030']]
    assert fixed_icon['draw'][0] == ['rectFill', 0, 0, 12, 12, '#440033']
    assert set(zip(fixed_icon['draw'][1][2::2], fixed_icon['draw'][1][3::2])) == {
        (x, y) for x in range(3, 6) for y in range(3, 6)}
    assert native_bar['trackColor'] == '#202040'
    fine_line = {'name': 'Kontur', 'width': 8, 'height': 8,
                 'pixels': [0xFFFFFF if 9 <= i <= 14 else None for i in range(64)]}
    downscaled = model.normalize_document({'name': 'Feine Linie', 'regions': [icon | {'bitmap': fine_line}]})
    _, white_line = model.build_payload(downscaled, lambda _: None)['layout']['regions'][0]['draw']
    assert white_line == ['pixels', '#FFFFFF', 4, 4, 5, 4, 6, 4, 7, 4]

    frames = [{'pixels': bitmap['pixels'], 'delay_ms': 200},
              {'pixels': [None, 0xFF8800, None, None], 'delay_ms': 400}]
    animation = bitmap | {'frames': frames}
    rule = {'kind': 'state', 'operator': 'equals', 'threshold': 'on', 'effects': {'bitmap': animation}}
    source = {'name': 'Animiert', 'regions': [icon | {'entity': 'binary_sensor.test',
              'box': [8, 2, 4, 8], 'rules': [rule]}]}
    normalized = model.normalize_document(source)
    cropped_background, animated = model.build_payload(normalized, lambda _: ('on', ''))['layout']['regions']
    assert cropped_background['draw'] == [['rectFill', 0, 0, 4, 8, '#440033']]
    assert animated['box'] == [8, 3, 4, 6]
    prefix, encoded = animated['icon'].split(',')
    gif = b64decode(encoded)
    assert prefix == 'data:image/gif;base64' and gif.startswith(b'GIF89a')
    assert unpack_from('<HH', gif, 6) == (4, 6) and gif.count(b'\x21\xf9\x04\x09') == 2
    for align, x in (('start', 8), ('center', 11), ('end', 14)):
        for valign, y in (('start', 2), ('center', 4), ('end', 6)):
            layout = model.normalize_document({'name': 'Animiert', 'regions': [icon | {
                'bitmap': animation, 'box': [8, 2, 12, 10], 'align': align, 'valign': valign,
            }]})
            animation_box = model.build_payload(layout, lambda _: None)['layout']['regions'][-1]['box']
            assert animation_box == [x, y, 6, 6]
    assert model.build_payload(normalized, lambda _: ('off', ''))['layout']['regions'][0]['draw']
    templates = import_module('tc002_control_center.templates')
    exported = templates.from_document(normalized, lambda _: None, kind='app', include_entities=True)
    assert templates.apply_choices(exported, ['binary_sensor.test'])[1] == normalized
    try:
        model.normalize_document({'name': 'Zu viele Bereiche', 'regions': [text, *[
            {'id': f'bar{i}', 'type': 'bar', 'box': [0, 0, 1, 1], 'fixed': 50} for i in range(15)]]})
    except model.InvalidLayout as error:
        assert '16 Bereiche' in str(error)
    else:
        raise AssertionError('accepted more than 16 native regions')


def test_layout_animations():
    from base64 import b64decode

    blink = {'mode': 'blink', 'period': 1200}
    text = {'id': 'label', 'type': 'text', 'box': [8, 0, 44, 16], 'font': 'matrix-light6',
            'text': 'TEST', 'color': '#FFFFFF', 'animation': blink, 'scroll': True}
    icon = {'id': 'icon', 'type': 'icon', 'box': [0, 0, 8, 8],
            'bitmap': {'name': 'Test', 'width': 2, 'height': 1, 'pixels': [0xFFFFFF, None]},
            'animation': {'mode': 'color', 'color': '#FF0000'}}
    layout = model.normalize_document({'name': 'Animation', 'background_animation': {'mode': 'gradient'},
        'background_gradient': {'enabled': True, 'stops': [
            {'value': 0, 'color': '#320426'}, {'value': 23, 'color': '#1A5867'}, {'value': 100, 'color': '#CC600C'}]},
        'regions': [text, icon]})
    assert model.normalize_document(layout) == layout
    data = model.build_payload(layout, lambda _: None)['layout']['regions']
    assert [gif.count(b'\x21\xf9\x04\x09') for gif in (b64decode(row['icon'].split(',')[1]) for row in data)] == [12, 2, 2]
    assert all(len(row['icon']) <= 8192 and 'scroll' not in row for row in data)
    assert data[0]['box'] == [0, 0, 52, 16]
    conditional = model.normalize_document({'name': 'Threshold', 'regions': [
        {**text, 'entity': 'sensor.co2', 'animation': None, 'rules': [
            {'operator': 'above', 'threshold': '1000', 'effects': {'color': '#FF0000', 'animation': blink}},
        ]},
    ]})
    steady = model.build_payload(conditional, lambda _: ('999', 'ppm'))['layout']['regions'][0]
    blinking = model.build_payload(conditional, lambda _: ('1100', 'ppm'))['layout']['regions'][0]
    assert 'text' in steady and steady['color'] == '#FFFFFF'
    assert b'\xff\x00\x00' in b64decode(blinking['icon'].split(',')[1])
    assert model.normalize_document(conditional) == conditional
    effects = model.normalize_document({
        'name': 'Background effects', 'background_animation': {'mode': 'rainbow', 'direction': 'left'},
        'regions': [
            {'id': 'gradient', 'type': 'text', 'box': [0, 0, 52, 16], 'text': 'Foreground',
             'background_gradient': layout['background_gradient'], 'background_animation': {'mode': 'blink'}},
            {'id': 'line', 'type': 'line', 'box': [0, 15, 52, 1], 'background': '#00FF00',
             'background_animation': {'mode': 'blend', 'color': '#FF0000'}},
        ],
    })
    regions = model.build_payload(effects, lambda _: None)['layout']['regions']
    assert len(regions) == 4 and regions[2]['text'] == 'Foreground'
    gif = lambda row: b64decode(row['icon'].split(',')[1])
    assert [gif(row).count(b'\x21\xf9\x04\x09') for row in (regions[0], regions[1], regions[3])] == [12, 2, 12]
    assert b'\xff\x47\x5e' in gif(regions[0]) and len(regions[0]['icon']) < 8192
    assert b'\xff\x00\x00' in gif(regions[3]) and b'\x00\xff\x00' in gif(regions[3])
    assert effects == model.normalize_document(effects)
    vertical = model.normalize_document(effects | {'background_animation': {'mode': 'rainbow', 'direction': 'down'}})
    assert model.build_payload(vertical, lambda _: None)['layout']['regions'][0]['icon'] != regions[0]['icon']
    try:
        model.normalize_document(layout | {'regions': [text | {'id': f'label-{index}'} for index in range(4)]})
    except model.InvalidLayout as error:
        assert 'vier animierte Bereiche' in str(error)
    else:
        raise AssertionError('accepted more than four image assets')


def test_localization():
    localization = import_module('tc002_control_center.localization')
    templates = import_module('tc002_control_center.templates')
    assert [localization.language_code(code) for code in ('de', 'de-CH', 'de-DE', 'DE_at', 'fr', 'en', None)] == [
        'de', 'de', 'de', 'de', 'en', 'en', 'en']
    assert localization.localize('Gib der App einen Namen.', 'fr') == 'Give the app a name.'
    assert (localization.localize('Der App-Name darf höchstens 80 Zeichen enthalten.', 'en')
            == 'The app name must contain at most 80 characters.')
    assert localization.localize('Befehl abgelehnt. HTTP 400', 'en') == 'Command rejected. HTTP 400'
    stock = templates.BUILTIN_TEMPLATES['door-state']
    original = deepcopy(stock)
    localized = localization.localize_panel_result(stock, 'layout_export', 'en', builtin_template=True)
    assert localized['document']['name'] == 'Door open or closed'
    assert localized['bindings'][0]['label'] == 'Door contact'
    assert localized['document']['regions'][1]['rules'][0]['effects']['text'] == 'OPEN'
    assert stock == original
    assert localization.localize_panel_result(stock, 'layout_export', 'de-CH', builtin_template=True) == original
    assert localization.localize_panel_result(stock, 'layout_export', 'en', builtin_template=False) == original
    for key, item in templates.BUILTIN_TEMPLATES.items():
        metadata = templates.bundled_template(key, item)
        assert metadata["description"] in localization.ENGLISH, key
    export = localization.localize_panel_result(
        templates.BUILTIN_TEMPLATES["energy-trio"], "layout_export", "fr", builtin_template=True)
    assert export["document"]["pages"][0]["name"] == "Battery level"
    assert templates.BUILTIN_TEMPLATES["energy-trio"]["document"]["pages"][0]["name"] == "Akkustand"
    calendar = templates.bundled_template("next-collection", templates.BUILTIN_TEMPLATES["next-collection"])
    prepared = {"file": templates.BUILTIN_TEMPLATES["next-collection"], "examples": calendar["examples"]}
    translated = localization.localize_panel_result(prepared, "layout_prepare", "en", builtin_template=True)
    assert translated["examples"][0]["feeds"]["tc002_calendar_summary"]["value"] == "PAPER"
    assert prepared["examples"][0]["feeds"]["tc002_calendar_summary"]["value"] == "PAPIER"


def test_region_rules():
    templates = import_module('tc002_control_center.templates')
    condition = {'operator': 'at_least', 'threshold': ' 1200 '}
    base = {'id': 'text', 'type': 'text', 'box': [0, 0, 52, 8], 'entity': 'sensor.co2'}
    lamp = {'id': 'lamp', 'type': 'icon', 'box': [1, 9, 1, 1], 'entity': 'binary_sensor.motion',
            'bitmap': {'name': 'Aus', 'width': 1, 'height': 1, 'pixels': [0xFFFFFF]},
            'rule': {'operator': 'equals', 'threshold': 'on', 'action': 'bitmap',
                     'value': {'name': 'An', 'width': 1, 'height': 1, 'pixels': [0x00FF00]}}}
    bar = {'id': 'bar', 'type': 'bar', 'box': [0, 13, 52, 2], 'entity': 'sensor.co2', 'max': 2000,
           'rule': {'operator': 'below', 'threshold': '1200', 'action': 'track', 'value': '#112233'}}
    text = base | {'rule': condition | {'action': 'text', 'value': 'Lüften'}}
    layout = model.normalize_document({'name': 'Regeln', 'regions': [text, lamp, bar]})
    assert model.entity_ids(layout) == {'sensor.co2', 'binary_sensor.motion'}
    values = {'sensor.co2': ('1200', 'ppm'), 'binary_sensor.motion': ('on', '')}

    def rendered(document=layout):
        return model.build_payload(document, values.get)['layout']['regions']

    assert rendered()[0]['text'] == 'Lüften'
    assert rendered()[1]['draw'] == [['pixels', '#00FF00', 0, 0]]
    values.update({'sensor.co2': ('1199.9', 'ppm'), 'binary_sensor.motion': ('unavailable', '')})
    assert rendered()[0]['text'] == '1199.9 ppm'
    assert rendered()[1]['draw'] == [['pixels', '#FFFFFF', 0, 0]]
    assert rendered()[2]['trackColor'] == '#112233'
    hidden = model.normalize_document({'name': 'Regel', 'regions': [
        base | {'rule': {'operator': 'not_equals', 'threshold': '1200', 'action': 'hide'}},
    ]})
    assert rendered(hidden)[0]['id'] == 'blank'
    scrolling = model.normalize_document({'name': 'Regel', 'regions': [
        base | {'scroll': False, 'rule': {'operator': 'at_most', 'threshold': '1200', 'action': 'scroll', 'value': True}},
    ]})
    assert rendered(scrolling)[0]['scroll'] == 'loop'
    values['sensor.co2'] = ('unavailable', '')
    assert rendered(hidden)[0]['text'] == '—' and rendered(scrolling)[0]['scroll'] == 'static'
    portable = templates.from_document(layout, lambda _: None, kind='app', include_entities=False)
    assert set(portable['bindings'][1]['regions']) == {'lamp'} and 'binary_sensor.motion' not in str(portable)
    _, remapped = templates.apply_choices(portable, ['sensor.other', 'binary_sensor.other'])
    assert remapped['regions'][1]['entity'] == 'binary_sensor.other'
    assert remapped['regions'][1]['rules'] == layout['regions'][1]['rules']
    for rule in (condition | {'action': 'color', 'value': 'red'},
                 condition | {'action': 'text', 'value': 'X', 'threshold': '1e999'},
                 condition | {'action': 'bitmap', 'value': lamp['bitmap']}):
        try:
            model.normalize_document({'name': 'Ungültig', 'regions': [base | {'rule': rule}]})
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError(f'accepted invalid region rule: {rule}')

    motif = {'name': 'Neu', 'width': 2, 'height': 1, 'pixels': [0xFFFFFF, None]}
    icon = {key: value for key, value in lamp.items() if key != 'rule'} | {
        'box': [1, 9, 2, 1], 'bitmap': motif, 'tint': '#AABBCC', 'rules': [
            {'entity': 'sensor.co2', 'operator': 'at_least', 'threshold': '1600', 'effects': {'tint': '#FF0000'}},
            {'entity': 'sensor.co2', 'operator': 'above', 'threshold': '1200', 'effects': {'tint': '#FFA500', 'bitmap': motif}},
            {'operator': 'equals', 'threshold': 'off', 'effects': {'hide': True}},
        ]}
    multi = model.normalize_document({'name': 'Icon-Regeln', 'regions': [icon]})
    assert model.entity_ids(multi) == {'sensor.co2', 'binary_sensor.motion'}
    for state, color in [('1600', '#FF0000'), ('1350', '#FFA500'), ('1200', '#AABBCC'), ('unknown', '#AABBCC')]:
        values.update({'sensor.co2': (state, 'ppm'), 'binary_sensor.motion': ('on', '')})
        assert rendered(multi)[0]['draw'] == [['pixels', color, 0, 0]]
    values['binary_sensor.motion'] = ('off', '')
    assert rendered(multi)[0]['id'] == 'blank'
    exported = templates.from_document(multi, lambda _: None, kind='app', include_entities=False)
    assert 'sensor.co2' not in str(exported) and exported['bindings'][1]['regions'] == ['lamp:0', 'lamp:1']
    _, imported = templates.apply_choices(exported, ['binary_sensor.other', 'sensor.other'])
    assert model.entity_ids(imported) == {'binary_sensor.other', 'sensor.other'}


def test_large_fonts_and_template_gallery():
    templates = import_module('tc002_control_center.templates')
    from tc002_control_center.raster_fonts import FIT_FONTS, PIXEL_GLYPHS, RASTER_FONTS, fit_text, raster_text, text_size

    def luminance(color):
        channels = [int(color[position:position + 2], 16) / 255 for position in (1, 3, 5)]
        linear = [value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4 for value in channels]
        return sum(channel * weight for channel, weight in zip(linear, (.2126, .7152, .0722), strict=True))

    def assert_fits(key, region, value, font):
        glyphs = PIXEL_GLYPHS.get(RASTER_FONTS.get(font, font))
        if not glyphs:
            return
        advance, boxes = 0, []
        for character in value:
            assert ord(character) in glyphs, (key, region['id'], character)
            step, x, y, width, *rows = glyphs[ord(character)]
            if width:
                boxes.append((advance + x, y, advance + x + width, y + len(rows)))
            advance += step
        if boxes:
            scale = 2 if font in RASTER_FONTS else 1
            width = (boxes[-1][2] - boxes[0][0]) * scale
            height = (max(box[3] for box in boxes) - min(box[1] for box in boxes)) * scale
            assert width <= region['box'][2] and height <= region['box'][3], (key, region['id'], value, width, height)
    for height in (10, 12, 14, 16):
        layout = model.normalize_document({'name': 'Schriftmuster', 'regions': [
            {'id': 'type', 'type': 'text', 'text': 'H', 'font': f'chunky-display-{height}', 'box': [0, 0, 52, 16]},
        ]})
        item = model.build_payload(layout, lambda _: None)['layout']['regions'][0]
        kind, color, *coordinates = item['draw'][0]
        pixels = list(zip(coordinates[::2], coordinates[1::2], strict=True))
        assert kind == 'pixels' and color == '#FFFFFF' and 'font' not in item
        assert len(set(y for _, y in pixels)) == height
        assert len(set(pixels)) == len(pixels) and all(0 <= x < 52 and 0 <= y < 16 for x, y in pixels)
    previews = templates.template_previews(templates.BUILTIN_TEMPLATES)
    assert {'chunky-large', 'humidity-icon', 'battery-icon'} <= previews.keys()
    assert all('source' not in binding for item in previews.values() for binding in item['bindings'])
    assert all('entity' not in region for item in previews.values() for region in item['document']['regions'])
    designed = templates.DESIGNED_TEMPLATES
    summaries = templates.template_summaries(templates.BUILTIN_TEMPLATES)
    collection = import_module('tc002_control_center.template_collection')
    background_palette = {item['color'] for item in collection.TC002_PALETTE['background']}
    accent_palette = {item['color'] for item in collection.TC002_PALETTE['accent']}
    assert len(background_palette) == 8 and len(accent_palette) == 9 and not background_palette & accent_palette
    assert len(designed) == 36 and len(templates.BUILTIN_TEMPLATES) == 43
    assert {tier: sum(item.get("tier") == tier for item in summaries.values())
            for tier in ("start", "variant", "merged")} == {"start": 28, "variant": 12, "merged": 3}
    for key, file in templates.BUILTIN_TEMPLATES.items():
        document = file["document"]
        for index, page in enumerate((document, *document.get("pages", [])), 1):
            texts = [region for region in page["regions"] if region["type"] == "text"]
            graphics = [region for region in page["regions"] if region["type"] in ("icon", "bar", "chart")]
            for text in texts:
                x, y, width, height = text["box"]
                for graphic in graphics:
                    gx, gy, gw, gh = graphic["box"]
                    assert max(gx - x - width, x - gx - gw, gy - y - height, y - gy - gh) >= 1, (
                        key, index, text["id"], graphic["id"],
                    )
    climate = templates.apply_choices(templates.BUILTIN_TEMPLATES["climate-dual-bars"], ["sensor.temp", "sensor.rh"])[1]
    scales = [region for region in climate["regions"] if region["type"] == "bar"]
    assert [(r["entity"], r["min"], r["max"], r["box"]) for r in scales] == [
        ("sensor.temp", 10, 34, [0, 14, 25, 2]), ("sensor.rh", 0, 100, [27, 14, 25, 2]),
    ]
    climate_readings = {"sensor.temp": ("21.7", "°C"), "sensor.rh": ("44", "%")}
    celsius = model.build_payload(climate, climate_readings.get)
    climate_readings["sensor.temp"] = ("71.06", "°F")
    assert model.build_payload(climate, climate_readings.get) == celsius
    climate_readings["sensor.rh"] = ("unavailable", "%")
    by_id = {region["id"]: region for region in model.build_payload(climate, climate_readings.get)["layout"]["regions"]}
    assert "humidity-scale" not in by_id and "temperature-scale" in by_id
    solar = templates.apply_choices(templates.BUILTIN_TEMPLATES["solar-load-bars"], ["sensor.pv", "sensor.load"])[1]
    readings = {"sensor.pv": ("1.2", "kW"), "sensor.load": ("500", "W")}
    assert next(r["text"] for r in model.build_payload(solar, readings.get)["layout"]["regions"] if r["id"] == "net") == "+700W"
    readings["sensor.load"] = ("2000", "W")
    assert next(r["text"] for r in model.build_payload(solar, readings.get)["layout"]["regions"] if r["id"] == "net") == "-800W"
    for key in ("air-trio", "energy-trio", "weather-trio", "comfort-zones", "triple-values"):
        assert len(templates.BUILTIN_TEMPLATES[key]["document"]["pages"]) == 1
    paired = templates.BUILTIN_TEMPLATES["dual-bars"]["document"]["regions"]
    assert {(region["min"], region["max"]) for region in paired if region["type"] == "bar"} == {(0, 100)}
    for key, file in templates.BUILTIN_TEMPLATES.items():
        if key in templates.READY_TEMPLATES:
            continue
        design = templates.bundled_template(key, file)
        document = file['document']
        assert document['background'] == '#000000' and 'background_gradient' not in document, key
        used = set()
        for region in document['regions']:
            kind = region['type']
            x, y, width, height = region['box']
            assert kind != 'line' and 'background' not in region and 'background_gradient' not in region, (key, region['id'])
            area = {(column, row) for column in range(x, x + width) for row in range(y, y + height)}
            assert used.isdisjoint(area), (key, region['id'])
            used.update(area)
            if kind in ('bar', 'chart'):
                assert len(region['gradient']['stops']) in (2, 3), (key, region['id'])
            if kind == 'text':
                assert region['align'] == 'center' and region['font'] in FIT_FONTS and region['fit_text'], key
            if kind == 'icon':
                size = region['icon_size']
                bitmap = region['bitmap']
                assert size in (8, 12) and width == size, (key, region['id'])
                assert height == size or (height == size - 2 and region.get("valign") == "start"
                                          and all(pixel is None for pixel in bitmap["pixels"][height * size:])), (key, region['id'])
                assert (bitmap['width'], bitmap['height']) == (size, size), (key, region['id'])
                assert len(bitmap['pixels']) == size ** 2 and any(pixel is None for pixel in bitmap['pixels'])
        if key in designed and key not in ('dual-bars', 'triple-values'):
            assert summaries[key]['designed'] and summaries[key]['description']
            assert any(len({pixel for pixel in region['bitmap']['pixels'] if pixel is not None}) > 1
                       for region in document['regions'] if region['type'] == 'icon'), key
        assert 'examples' not in templates.normalize_file(file) and previews[key]['examples'] == design['examples']
        assert len(file['bindings']) == len(design['examples'])
        entities = [f'sensor.example_{index}' for index in range(len(file['bindings']))]
        _, document = templates.apply_choices(file, entities)
        examples = dict(zip(entities, design['examples'], strict=True))
        units = dict(zip(entities, (binding['unit'] or ('°C' if binding['device_class'] == 'temperature' else '')
                                    for binding in file['bindings']), strict=True))
        series = {(region['entity'], region['window']): {'values': examples[region['entity']]['values']}
                  for region in document['regions'] if region['type'] == 'chart'}
        payload = model.build_payload(document, lambda entity: (examples[entity]['state'], units[entity]), series=series)
        assert 1 <= len(payload['layout']['regions']) <= 16
        assert all(any(kind in region for kind in ('text', 'draw', 'icon', 'progress')) for region in payload['layout']['regions'])
        by_id = {region['id']: region for region in payload['layout']['regions']}
        for region in document['regions']:
            if region['type'] != 'text':
                continue
            rendered = by_id[region['id']]
            rules = model.region_rules(region)
            entity = region['entity']
            sample_state = examples[entity]['state'] if entity else None
            rule_text = next((rule['effects']['text'] for rule in rules
                              if rule['threshold'] == sample_state and 'text' in rule['effects']), None)
            if rule_text is not None:
                value = rule_text
            elif entity:
                reading = model._region_reading(region, (sample_state, units[entity]),
                                                lambda source: (examples[source]["state"], units[source]), None, series)
                state, unit = model._display_reading(region, reading)
                value = model._reading_text(region, state, unit, region['decimals'])
            else:
                value = region['text']
            width, height = region['box'][2:]
            fitted, font = fit_text(value, region['font'], width, height)
            assert fitted == value, (key, region['id'], value, fitted)
            assert_fits(key, region, value, font)
            if region['font'] in RASTER_FONTS:
                assert rendered['draw'][0][2:] == raster_text(value, font, region['align'], width, height), (key, region['id'])
            else:
                assert (rendered['text'], rendered['font']) == (value, font), (key, region['id'])
            foregrounds = {rendered['color'], region['color'], *(stop['color'] for stop in region.get('gradient', {}).get('stops', [])),
                           *(rule['effects']['color'] for rule in region.get('rules', []) if 'color' in rule['effects'])}
            for foreground in foregrounds:
                contrast = (luminance(foreground) + .05) / .05
                assert contrast >= 7, (key, region['id'], foreground, contrast)
        if key == 'battery-neon':
            assert any(region.get('icon', '').startswith('data:image/gif;base64,') for region in payload['layout']['regions'])
            paused = model.build_payload(document, lambda entity: ('off' if entity == entities[1] else '84', units[entity]))
            assert not any('icon' in region for region in paused['layout']['regions'])

    for key, samples in {
        'temperature-zones': [("23.6", "°C"), ("-18.5", "°C")],
        'power-compare': [("12345", "W"), ("10", "kW")],
        'energy-meter': [("-12345", "W"), ("123456.7", "kWh")],
        'weather-trio': [("-24", "°C"), ("100", "%"), ("162.5", "mm")],
        'air-trio': [("10000", "ppm"), ("-18.5", "°C"), ("100", "%")],
        'energy-trio': [("12345", "W"), ("12.345", "kW"), ("100", "%")],
        'climate-duet': [("-18.5", "°C"), ("100", "%")],
        'energy-dual': [("12345", "W"), ("100", "%")],
    }.items():
        choices = [f"sensor.value_{index}" for index in range(len(samples))]
        document = templates.apply_choices(templates.BUILTIN_TEMPLATES[key], choices)[1]
        read = dict(zip(choices, samples, strict=True)).get
        rendered = model.build_payload(document, read)['layout']['regions']
        for region in rendered:
            if 'text' in region:
                assert not region['text'].endswith('...'), (key, region)
                assert text_size(region['text'], region['font'])[0] <= region['box'][2], (key, region)
    document = templates.apply_choices(templates.BUILTIN_TEMPLATES['solar-arc'], ['sensor.solar'])[1]
    for unit, value, values in (("W", "1250", [0, 480, 1250]), ("kW", "1.25", [0, .48, 1.25])):
        equivalent = model.build_payload(document, lambda _: (value, unit),
                                         series={("sensor.solar", 360): {"values": values}})
        if unit == "W":
            solar_watts = equivalent
        else:
            assert equivalent == solar_watts
    document = templates.apply_choices(templates.BUILTIN_TEMPLATES['solar-load-bars'], ['sensor.solar', 'sensor.load'])[1]
    watts = model.build_payload(document, lambda _: ("1000", "W"))
    kilowatts = model.build_payload(document, lambda _: ("1", "kW"))
    assert watts == kilowatts

    energy = templates.BUILTIN_TEMPLATES['energy-trio']
    states = [SimpleNamespace(entity_id='sensor.power', attributes={'device_class': 'power', 'unit_of_measurement': 'W'}),
              SimpleNamespace(entity_id='sensor.battery', attributes={'device_class': 'battery', 'unit_of_measurement': '%'})]
    prepared = templates.prepare_file(energy, states)
    assert prepared['choices'] == ['', '', 'sensor.battery']
    assert [binding['label'] for binding in prepared['file']['bindings']] == ['Solarleistung', 'Stromverbrauch', 'Akkustand']
    choices = ['sensor.pv', 'sensor.load', 'sensor.battery']
    file, document = templates.apply_choices(prepared['file'], choices)
    assert {region["entity"] for page in (document, *document["pages"]) for region in page["regions"]
            if region["entity"]} == set(choices)
    assert templates.prepare_file(file, states + [SimpleNamespace(entity_id=key, attributes=states[0].attributes)
                                                  for key in choices[:2]])['choices'] == choices
    assert [binding['label'] for binding in templates.normalize_file(file, include_entities=False)['bindings']] == [
        'Solarleistung', 'Stromverbrauch', 'Akkustand']


def test_ready_apps_and_retired_rotation():
    from tc002_control_center import templates
    from tc002_control_center.inputs import normalize_bindings, normalize_profiles

    expected = {"hourly-weather": "weather", "now-playing": "media_player", "next-collection": "calendar"}
    assert {key: item["bindings"][0]["domain"] for key, item in templates.BUILTIN_TEMPLATES.items()
            if key in templates.READY_TEMPLATES} == expected
    for key, domain in expected.items():
        source = SimpleNamespace(entity_id=f"{domain}.home", attributes={"supported_features": 2} if domain == "weather" else {})
        file = templates.BUILTIN_TEMPLATES[key]
        prepared = templates.prepare_file(file, [source])
        assert prepared["choices"] == [source.entity_id]
        template = templates.bundled_template(key, file)
        sample = template["examples"][0]
        draft = templates.apply_choices(file, prepared["choices"])[1]
        assert (len(draft.get("pages", [])) == 2) == (domain == "weather")

        def reading(_entity, attribute):
            if attribute in sample.get("attributes", {}):
                return sample["attributes"][attribute], ""
            value = sample.get("feeds", {}).get(attribute)
            return (str(value["value"]), value.get("unit", "")) if value else None

        for page in [draft, *draft.get("pages", [])]:
            payload = model.build_payload(page, lambda _: (sample["state"], ""), read_attribute=reading)
            assert all(item.get("text") != "—" for item in payload["layout"]["regions"])
        try:
            templates.apply_choices(file, ["sensor.wrong"])
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError("A ready-made app accepted a mismatched entity")

    legacy = {
        "left": {"action": "pause_rotation", "seconds": 60},
        "right": {"action": "sequence", "actions": [{"action": "pause_rotation"}, {"action": "next"}]},
    }
    profiles = normalize_profiles({"rotations": {"Abend": ["Time"]}, "active_rotation": "Abend",
                                   "inputs": {"Alltag": legacy}, "active_inputs": "Alltag"})
    bindings = normalize_bindings(legacy, restore=True)
    assert bindings == {"right": {"action": "next", "target": ""}}
    assert profiles == {"inputs": {"Alltag": bindings}, "active_inputs": "Alltag"}
    try:
        normalize_bindings(legacy)
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError("Timed pause was accepted as a new action")


def test_text_value_gradient():
    templates = import_module('tc002_control_center.templates')
    source = {'name': 'Farbwert', 'regions': [
        {'type': 'text', 'id': 'value', 'box': [0, 0, 52, 16], 'entity': 'sensor.co2',
         'color': '#CCCDEF', 'gradient': {'enabled': True, 'stops': [
             {'value': 400, 'color': '#00FF00'}, {'value': 800, 'color': '#FF8000'}, {'value': 1200, 'color': '#FF0000'},
         ]}},
    ]}
    document = model.normalize_document(source)
    for reading, expected in [('350', '#00FF00'), ('6e2', '#80C000'), ('800', '#FF8000'),
                              ('1000', '#FF4000'), ('1800', '#FF0000'), ('unavailable', '#CCCDEF'), ('auto', '#CCCDEF')]:
        payload = model.build_payload(document, lambda _: (reading, 'ppm'))
        assert payload['layout']['regions'][0]['color'] == expected
    item = document['regions'][0]
    with_rule = model.normalize_document({'name': 'Farbregel', 'regions': [item | {
        'font': 'chunky-display-14', 'show_unit': False,
        'rules': [{'operator': 'above', 'threshold': '1400', 'effects': {'color': '#3333FF'}}],
    }]})
    for reading, expected in [('1000', '#FF4000'), ('1500', '#3333FF')]:
        rendered = model.build_payload(with_rule, lambda _: (reading, 'ppm'))['layout']['regions'][0]
        assert rendered['draw'][0][1] == expected
    file = templates.from_document(with_rule, lambda _: None, kind='app', include_entities=False)
    assert templates.apply_choices(file, ['sensor.co2'])[1] == with_rule


def test_background_gradients():
    stops = [{'value': 0, 'color': '#000000'}, {'value': 50, 'color': '#800020'}, {'value': 100, 'color': '#FF0050'}]
    gradient = {'enabled': True, 'direction': 'vertical', 'stops': stops}
    text = {'id': 'text', 'type': 'text', 'text': 'Hallo', 'box': [0, 0, 5, 3], 'background_gradient': gradient}
    bar = {'id': 'bar', 'type': 'bar', 'fixed': 50, 'box': [0, 0, 6, 2],
           'background_gradient': gradient, 'gradient': gradient}
    layout = model.normalize_document({'name': 'Hintergrund', 'regions': [text, bar],
                                       'background_gradient': gradient | {'direction': 'horizontal'}})
    backdrop, text_backdrop, foreground, track = model.build_payload(layout, lambda _: None)['layout']['regions']
    assert backdrop['draw'][0] == ['rectFill', 0, 0, 1, 16, '#000000']
    assert ['rectFill', 51, 0, 1, 16, '#FF0050'] in backdrop['draw']
    assert text_backdrop['draw'][1] == ['rectFill', 0, 1, 5, 1, '#800020']
    assert foreground['text'] == 'Hallo'
    assert track['draw'][:2] == [['rectFill', 0, 0, 6, 1, '#000000'], ['rectFill', 0, 1, 6, 1, '#FF0050']]
    assert all(command[1] < 3 for command in track['draw'][2:])
    templates = import_module('tc002_control_center.templates')
    file = templates.from_document(layout, lambda _: None, kind='template', include_entities=False)
    assert templates.apply_choices(file, [])[1] == layout
    try:
        model.normalize_document(layout | {'background_gradient': gradient | {
            'stops': [stops[0], stops[1] | {'value': 105}]} })
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('accepted a gradient position outside 0 to 100 percent')
    # Legacy smoothing flags are ignored. A dark blue background stays a uniform fill.
    blue = {'enabled': True, 'direction': 'horizontal', 'stops': [
        {'value': 0, 'color': '#000033'}, {'value': 100, 'color': '#000033'},
    ]}
    item = {'id': 'top', 'type': 'text', 'text': 'Test', 'box': [0, 0, 52, 8]}
    legacy = model.normalize_document({'name': 'Dunkel', 'regions': [item], 'background_gradient': blue | {'smooth': True}})
    assert 'smooth' not in legacy['background_gradient']
    render = {'brightness': 33, 'gamma': 1.9}
    command = model.build_payload(legacy, lambda _: None, display_settings=render)['layout']['regions'][0]['draw']
    assert command == [['rectFill', 0, 0, 52, 16, '#000033']]
    affected = model.normalize_document({'name': 'Violett', 'background': '#261239',
        'regions': [item | {'background': '#261239'}, {'id': 'blue', 'type': 'text', 'box': [0, 8, 52, 8], 'text': 'Blau',
            'background_gradient': {'enabled': True, 'direction': 'vertical', 'stops': [
                {'value': 0, 'color': '#000000'}, {'value': 100, 'color': '#3669CE'}]}}]})
    output = model.build_payload(affected, lambda _: None, display_settings=render)['layout']
    assert output['backgroundColor'] == '#281239' and affected['background'] == '#261239'
    assert output['regions'][0]['draw'] == [['rectFill', 0, 0, 52, 8, '#281239']]
    blue_ramp = output['regions'][2]['draw']
    assert len(blue_ramp) == 8 and all(draw[0] == 'rectFill' for draw in blue_ramp)
    assert blue_ramp[0][-1] == '#000000' and blue_ramp[-1][-1] == '#3669CE'
    for settings in (render | {'brightness': 255}, render | {'colorTint': '#DDEEFF'}):
        assert model.build_payload(affected, lambda _: None, display_settings=settings)['layout']['backgroundColor'] == '#261239'


def test_separator_line():
    line = {'id': 'line', 'type': 'line', 'box': [12, 1, 2, 14], 'color': '#66CCFF',
            'entity': 'binary_sensor.motion', 'rules': [
                {'operator': 'equals', 'threshold': 'off', 'effects': {'hide': True}},
            ]}
    layout = model.normalize_document({'name': 'Trennlinie', 'regions': [line]})
    visible = model.build_payload(layout, lambda _: ('on', ''))['layout']['regions'][0]
    assert visible['box'] == [12, 1, 2, 14] and visible['draw'] == [['rectFill', 0, 0, 2, 14, '#66CCFF']]
    hidden = model.build_payload(layout, lambda _: ('off', ''))['layout']['regions'][0]
    assert hidden['id'] == 'blank'
    templates = import_module('tc002_control_center.templates')
    exported = templates.from_document(layout, lambda _: None, kind='template', include_entities=False)
    assert templates.apply_choices(exported, ['binary_sensor.motion'])[1] == layout


async def test_charts():
    from tc002_control_center.charts import chart_pixels, peak_states, sample_states
    from tc002_control_center.templates import apply_choices, from_document

    def row(timestamp, state):
        return SimpleNamespace(last_updated_timestamp=timestamp, state=state)

    values = sample_states([row(0, '5'), row(600, '9'), row(1800, 'unavailable'), row(3000, '20')], 3600, 60)
    assert len(values) == 52 and (values[0], values[13], values[30], values[-1]) == (5, 9, None, 20)
    assert sample_states([row(2000, 'nan'), row(3200, '12')], 3600, 60)[0] is None
    brief_peak = [row(0, '150'), row(100, '980'), row(110, '150')]
    assert max(sample_states(brief_peak, 3600, 60)) == 150
    assert list(peak_states(brief_peak, 3600, 60, 16)) == [980] + [150] * 15
    boundaries = [row(0, '5'), row(1200, 'unavailable'), row(2400, '0'), row(3600, '9')]
    assert list(peak_states(boundaries, 3600, 60, 3)) == [5, None, 9]
    base = {'id': 'plot', 'type': 'chart', 'entity': 'sensor.trend', 'box': [3, 2, 5, 4],
            'window': 60, 'chart_type': 'line', 'scale': 'fixed', 'min': 0, 'max': 3}
    layout = model.normalize_document({'name': 'Trend', 'regions': [base]})
    chart = layout['regions'][0]
    assert chart_pixels(chart, [0, 1, None, 3, 2]) == [0, 3, 1, 2, 3, 0, 4, 1]
    assert chart_pixels(chart | {'chart_type': 'bar'}, [0, 2, 1, 2, 3]) == [
        0, 3, 2, 1, 2, 2, 2, 3, 4, 0, 4, 1, 4, 2, 4, 3,
    ]
    assert chart_pixels(chart | {'scale': 'auto', 'box': [0, 0, 1, 3]}, [5]) == [0, 1]
    thick = chart_pixels(chart | {'line_width': 3}, [0, 1, None, 3, 2])
    assert len(thick) > 8 and 2 not in thick[::2], 'thick lines should preserve a gap'
    exported = from_document(layout, lambda _: None, kind='app', include_entities=False)
    _, restored = apply_choices(exported, ['sensor.other'])
    assert restored['regions'][0] == chart | {'entity': 'sensor.other'}
    for fields in ({'window': 61}, {'min': 5}, {'chart_type': 'other'}, {'line_width': 0}, {'bar_gap': 17},
                   {'gradient': {'enabled': True, 'stops': [{'value': 0, 'color': '#FF0000'}] * 2}}):
        try:
            model.normalize_document({'name': 'Falsch', 'regions': [base | fields]})
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError(f'Accepted invalid chart: {fields}')

    gradient = {'enabled': True, 'stops': [
        {'value': 100, 'color': '#0000ff'}, {'value': 0, 'color': '#FF0000'}, {'value': 50, 'color': '#00FF00'},
    ]}
    graph = base | {'chart_type': 'bar', 'box': [0, 3, 5, 3], 'bar_width': 2, 'bar_gap': 1,
                    'max': 100, 'gradient': gradient}
    progress = {'id': 'fill', 'type': 'bar', 'box': [0, 0, 5, 2], 'fixed': 100, 'track': '#222222', 'gradient': gradient}
    coloured = model.normalize_document({'name': 'Verlauf', 'regions': [graph, progress]})
    assert [stop['value'] for stop in coloured['regions'][0]['gradient']['stops']] == [0, 50, 100]
    rendered = model.build_payload(coloured, lambda _: None, series={('sensor.trend', 60): {'values': [0, 100]}})
    drawing, bar = rendered['layout']['regions']
    assert drawing['draw'] == [
        ['pixels', '#FF0000', 0, 2, 1, 2, 3, 2, 4, 2], ['pixels', '#0000FF', 3, 0, 4, 0],
        ['pixels', '#00FF00', 3, 1, 4, 1],
    ]
    assert [command[-1] for command in bar['draw']] == ['#222222', '#FF0000', '#808000', '#00FF00', '#008080', '#0000FF']
    styled = graph | {'rules': [{'operator': 'above', 'threshold': '10', 'effects': {'color': '#ABCDEF'}}]}
    layout_with_rule = model.normalize_document({'name': 'Regelvorrang', 'regions': [styled]})
    styled_draw = model.build_payload(layout_with_rule, lambda _: ('12', ''), series={('sensor.trend', 60): {'values': [0, 100]}})
    assert [command[1] for command in styled_draw['layout']['regions'][0]['draw']] == ['#ABCDEF']

    jobs = []
    changes = [0, 3]

    class Recorder:
        async def async_add_executor_job(self, function, *args):
            jobs.append(args)
            return function(*args)

    def recorded(_, start, end, entities, **kwargs):
        assert kwargs['no_attributes'] and entities == ['sensor.trend']
        return {'sensor.trend': [row(start.timestamp(), str(changes[0])),
                                 row(end.timestamp() - 60, str(changes[1]))]}

    recorder_module.history.get_significant_states = recorded
    clock = Clock()
    hass = SimpleNamespace(states={'sensor.trend': SimpleNamespace(state='3', attributes={})}, recorder=Recorder())
    app = runtime.ClockRuntime(hass, SimpleNamespace(entry_id='charts', data={'uid': clock.uid}), clock)
    queries = [{'entity': 'sensor.trend', 'window': window} for window in (60, 360)]
    preview = await app.async_chart_preview(queries)
    assert preview['sensor.trend/60']['values'][-1] == 3 and len(jobs) == 1
    await app.async_test(layout)
    assert clock.notifications[-1]['layout']['regions'][0]['draw'][0][0] == 'pixels'
    saved = await app.async_save(layout)
    key = saved['key']
    await app.async_publish(key, 1)
    assert len(jobs) == 1
    first_payload = clock.apps[key]
    await app._sync()
    assert clock.apps[key] is first_payload
    changes[:] = [2, 1]
    app.history._cache.clear()
    await app._sync()
    assert clock.apps[key] != first_payload and len(jobs) == 2
    offline = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='off', data={}), clock)
    assert (await offline.async_chart_preview(queries))['sensor.trend/60']['status'] == 'no_recorder'


async def test_app_configuration():
    class ConfigurationClock(Clock):
        face = 'sheet'
        days = ['sunday', 'saturday']
        speed = 2

        def __init__(self):
            super().__init__()
            self.patches = []

        async def request(self, method, path, payload=None):
            if path == 'apps':
                return [{'name': 'Time', 'origin': 'builtin', 'config': True, 'inLoop': True},
                        {'name': 'Weather', 'origin': 'script', 'config': True, 'headless': True,
                         'meta': {'name': 'Wetter'}},
                        {'name': 'other', 'origin': 'pushed', 'config': True}]
            if path == 'apps/builtin/Time/config':
                if method == 'GET':
                    return time_config(self.face, self.days)
                assert method == 'PATCH'
                self.patches.append(payload)
                self.face = payload.get('clockFace', self.face)
                self.days = payload.get('weekdayBar', {}).get('weekendDays', self.days)
                return {'ok': True, 'error': None}
            if path == 'apps/Weather/config':
                if method == 'GET':
                    return {'name': 'Weather', 'fields': [
                        {'key': 'speed', 'type': 'slider', 'label': 'Speed', 'min': 1, 'max': 5, 'value': self.speed},
                        {'key': 'invalid', 'type': 'other', 'value': {}},
                    ]}
                self.patches.append(payload)
                self.speed = payload['speed']
                return {'ok': True, 'error': {'message': 'Error restarting'}}
            return await super().request(method, path, payload)

    clock = ConfigurationClock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='config', data={'uid': clock.uid}), clock)
    time = await app.async_app_config('Time')
    assert time['fields'][0]['value'] == 'sheet' and time['fields'][-1]['value'] == ['saturday', 'sunday']
    assert not clock.patches and [row['configurable'] for row in app.get_state()['inventory']] == [True, True, False]
    await app.async_save_app_config('Time', {'clockFace': 'sheet'}, {'clockFace': 'sheet'})
    assert not clock.patches
    await app.async_save_app_config('Time', {'clockFace': 'ring', 'weekdayBar.weekendDays': ['friday']},
                                    {'clockFace': 'sheet', 'weekdayBar.weekendDays': ['saturday', 'sunday']})
    assert clock.patches == [{'clockFace': 'ring', 'weekdayBar': {'weekendDays': ['friday']}}]
    try:
        await app.async_save_app_config('Time', {'clockFace': 'big'}, {'clockFace': 'sheet'})
    except runtime.RevisionConflict:
        pass
    else:
        raise AssertionError('Concurrent edit was overwritten')
    for name, field, value in [('Time', 'clockFace', 'other'), ('Weather', 'speed', 10), ('other', 'clockFace', 'big')]:
        try:
            await app.async_save_app_config(name, {field: value}, {field: None})
        except model.InvalidLayout:
            pass
        else:
            raise AssertionError('Invalid field was written')
    assert len(clock.patches) == 1
    script = await app.async_save_app_config('Weather', {'speed': 4}, {'speed': 2})
    assert script['title'] == 'Wetter' and script['omitted'] == 1 and script['restart_error']
    assert clock.patches[-1] == {'speed': 4}


async def test_dashboard_recovery():
    clock = RotationClock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='dashboard', data={'uid': clock.uid}), clock)
    app._entity_changed = lambda _: None
    app._warning_tick = lambda _: None
    initial = app.get_state()
    assert 'apps' not in app.get_state(initial['apps_version'])
    layout = test_model()
    saved = await app.async_save(layout)
    key = saved['key']
    assert 'apps' in app.get_state(initial['apps_version'])
    clock.error = AwtrixError('offline', 'simulated interruption')
    try:
        await app.async_publish(key, 1)
    except AwtrixError:
        pass
    else:
        raise AssertionError('publish unexpectedly completed')
    await app.async_save(layout | {'name': 'New draft'}, key, 1)
    await app._sync()
    assert app.records[key]['operation'] == 'publish' and not app.get_state()['diagnostics']['last_sync']
    clock.error = None
    await app._sync()
    assert app.records[key]['published']['name'] == layout['name']
    assert app.records[key]['draft']['name'] == 'New draft' and app.get_state()['diagnostics']['last_sync']

    clock.disabled.append('Date')
    plan = schedule.default_plan()
    plan['rules'] = [{'id': name, 'kind': 'app', 'app': name, 'at': '08:00', 'until': '09:00',
                      'days': list(range(7))} for name in ('Time', 'Date')]
    await app.async_save_plan(plan, 0)
    await app._read_inventory()
    await app._apply_plan(datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
    assert set(clock.disabled) >= {'Time', 'Date'}
    await app.async_save_plan(schedule.default_plan(), 1)
    await app._apply_plan(datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
    assert 'Time' not in clock.disabled and 'Date' in clock.disabled


async def test_interrupted_device_changes_and_screen():
    clock = Clock()
    app = runtime.ClockRuntime(SimpleNamespace(states={}), SimpleNamespace(entry_id='recovery', data={'uid': clock.uid}), clock)
    layout = model.normalize_document({'name': 'Clock', 'duration': 5, 'regions': [
        {'id': 'text', 'type': 'text', 'text': 'Test', 'box': [0, 0, 52, 16]},
    ]})
    key = (await app.async_save(layout))['key']
    await app.async_publish(key, 1)
    await app.async_save(layout | {'duration': 19, 'background': '#008800'}, key, 2)

    save = app.store.async_save
    fail_final_write = True

    async def save_once(data):
        nonlocal fail_final_write
        if fail_final_write and not data['apps'].get(key, {}).get('operation'):
            fail_final_write = False
            raise OSError('simulated storage failure after the device action')
        await save(data)

    app.store.async_save = save_once
    try:
        await app.async_set_app_duration(key, 3, 9)
    except OSError:
        pass
    else:
        raise AssertionError('the duration edit did not surface the storage failure')
    assert clock.apps[key]['durationMs'] == 9000 and Store.data['apps'][key]['operation'] == 'publish'
    assert Store.data['apps'][key]['pending_layout']['duration'] == 9
    await app._sync()
    saved = app.records[key]
    assert 'operation' not in saved and saved['revision'] == 4 and saved['published']['duration'] == 9
    assert saved['draft']['duration'] == 19 and saved['draft']['background'] == '#008800'

    request = clock.request
    frame = {'width': 52, 'height': 16, 'pixels': [0x112233] * 832}
    new_active = None

    async def device(method, path, payload=None):
        if path == 'display/screen':
            if new_active:
                app._active_app(SimpleNamespace(payload=new_active))
            return frame
        if method == 'DELETE' and path == f'apps/{key}' and key not in clock.apps:
            raise AwtrixError('rejected', 'already missing', status=404)
        return await request(method, path, payload)

    clock.request = device
    fail_final_write = True
    try:
        await app.async_delete(key, 4)
    except OSError:
        pass
    else:
        raise AssertionError('the delete did not surface the storage failure')
    assert key not in clock.apps and Store.data['apps'][key]['operation'] == 'delete'
    await app._sync()
    assert key not in Store.data['apps'] and key not in app.records

    app._active_app(SimpleNamespace(payload='Time'))
    still = await app.async_screen()
    assert still['active'] == 'Time' and still['app_preview'] and not still['transitioning']
    new_active = 'Date'
    switched = await app.async_screen()
    assert switched['active'] == 'Date' and switched['transitioning'] and not switched['app_preview']
    frame['pixels'][-1] = False
    try:
        await app.async_screen()
    except AwtrixError as error:
        assert error.code == 'protocol'
    else:
        raise AssertionError('non-RGB data was presented as an up-to-date frame')


async def test_native_import_and_upload():
    import json
    from tc002_control_center.native_import import prepare_native
    from tc002_control_center.templates import apply_choices
    from tc002_control_center.backup import export_file, native_snapshot, normalize_snapshot

    imported = prepare_native({'durationMs': 5200, 'layout': {'version': 1, 'backgroundColor': '#123', 'regions': [
        {'id': 'value', 'text': '900 ppm', 'box': [0, 0, 50, 8], 'color': [255, 0, 0], 'scroll': 'static'},
        {'id': 'level', 'progress': 25, 'box': [0, 10, 52, 2]},
        {'id': 'pixels', 'draw': [['pixels', '#ABC', 0, 0, 1, 1]], 'box': [0, 8, 2, 2]},
        {'id': 'native-icon', 'icon': 'weather', 'box': [40, 8, 12, 8]},
    ]}}, 'Migrated', [])
    assert imported['notes'] and imported['choices'] == ['', '']
    layout = imported['file']['document']
    assert layout['duration'] == 6 and layout['background'] == '#112233'
    assert layout['regions'][1]['fixed'] == 25 and layout['regions'][2]['bitmap']['pixels'][0] == 0xAABBCC
    assert model.build_payload(layout, lambda _: None)['layout']['regions'][1]['progress'] == 25
    _, mapped = apply_choices(imported['file'], ['sensor.trend', ''])
    assert mapped['regions'][0]['text'] == '' and mapped['regions'][0]['entity'] == 'sensor.trend'

    class States(dict):
        def async_all(self):
            return []

    async def executor(function, *args):
        return function(*args)

    clock = RotationClock()
    app = runtime.ClockRuntime(SimpleNamespace(states=States(), async_add_executor_job=executor),
                               SimpleNamespace(entry_id='chunks', data={'uid': clock.uid}), clock)
    app._entity_changed = lambda _: None
    bitmap = {'name': 'Test', 'width': 52, 'height': 16, 'pixels': [10000000 + i % 255 for i in range(832)]}
    draft = model.normalize_document({'name': 'Demo', 'regions': [
        {'id': f'icon{i}', 'type': 'icon', 'box': [0, 0, 52, 16], 'bitmap': bitmap} for i in range(4)]})
    snapshot = normalize_snapshot({
        'apps': {f'tc2-{i:024x}': {'draft': draft, 'published': None} for i in range(25)},
        'templates': {}, 'icons': {}, 'warnings': {}, 'plan': schedule.default_plan(), 'input_bindings': {},
        'brightness_mode': 'fixed', 'native': native_snapshot(clock.settings, True, clock.rows()),
    })
    exported = export_file(snapshot, lambda _: None, False)
    raw = json.dumps(exported, indent=2)
    assert len(raw) > 2 * 1024 * 1024
    token = None
    for i in range(0, len(raw), 262144):
        result = await app.backup.async_upload(token, 'owner', raw[i:i + 262144], i + 262144 >= len(raw))
        token = result['token']
    assert result['inspection']['counts']['apps'] == 25
    assert app.backup.uploaded_backup(token, 'owner') == exported
    try:
        app.backup.uploaded_backup(token, 'another-admin')
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('backup staging leaked to another session')
    await app.backup.async_restore(app.backup.uploaded_backup(token, 'owner'), {})
    assert len(app.records) == 25 and not app.backup.pending


async def test_connection_reconfiguration():
    import json
    import re

    class Flow:
        def __init_subclass__(cls, *, domain):
            super().__init_subclass__()

        def _get_reconfigure_entry(self):
            return self.entry

        @staticmethod
        def add_suggested_values_to_schema(schema, values):
            return schema

        @staticmethod
        def async_show_form(**fields):
            return fields

        @staticmethod
        def async_update_reload_and_abort(entry, *, data_updates):
            return data_updates

    class DeviceClient:
        def __init__(self, _session, _host, _username, password):
            assert password == 'unchanged-test-password'

        async def verify(self):
            return {'uid': '0123456789ab'}

    fake_module('voluptuous', Schema=lambda fields: fields, Required=lambda key: key,
                Optional=lambda key, **_: key)
    fake_module('homeassistant.config_entries', ConfigFlow=Flow, SOURCE_USER='user')
    fake_module('homeassistant.helpers.aiohttp_client', async_get_clientsession=lambda _: None)
    fake_module('homeassistant.helpers.selector', TextSelector=lambda config: config,
                TextSelectorConfig=lambda **fields: fields, TextSelectorType=SimpleNamespace(PASSWORD='password'))
    client = import_module('tc002_control_center.client')
    client.AwtrixClient = DeviceClient
    client.PREFIX = re.compile(r'[a-z0-9_/]+')
    client.UID = re.compile(r'[a-f0-9]{12}')
    client.clean_host = str
    config_flow = import_module('tc002_control_center.config_flow')
    flow = config_flow.TC002ConfigFlow()
    flow.hass = SimpleNamespace()
    flow.entry = SimpleNamespace(data={'uid': '0123456789ab', 'username': 'test', 'password': 'unchanged-test-password'})
    received = ['fedcba987654', '0123456789ab']
    unsubscribed = []

    async def subscribe(_hass, topic, callback):
        assert topic == 'room/clock/state/device'
        callback(SimpleNamespace(payload=json.dumps({'uid': received.pop(0)})))
        return lambda: unsubscribed.append(topic)

    config_flow.mqtt.async_subscribe = subscribe
    input_data = {'host': 'clock', 'prefix': 'room/clock', 'username': 'test'}
    wrong = await flow.async_step_reconfigure(input_data | {'mqtt_skip': True})
    assert wrong['errors']['base'] == 'mqtt_mismatch'
    saved = await flow.async_step_reconfigure(input_data)
    assert saved['uid'] == '0123456789ab' and saved['prefix'] == 'room/clock' and len(unsubscribed) == 2
    config_flow.mqtt.is_connected = lambda _: False
    assert (await flow.async_step_reconfigure(input_data))['errors']['base'] == 'mqtt_unverified'
    assert (await flow.async_step_reconfigure(input_data | {'mqtt_skip': True})) == saved


async def test_pilot_storage_startup():
    clock = Clock()
    entry = SimpleNamespace(entry_id="existing-entry", data={"uid": clock.uid, "prefix": "demo/clock"})
    app = runtime.ClockRuntime(SimpleNamespace(states={}), entry, clock)
    layout = test_model()
    plan = schedule.default_plan()
    plan["indicators"] = {"2": {"enabled": True, "rules": [
        {"entity": "binary_sensor.demo_door", "operator": "equals", "threshold": "on",
         "power": True, "effect": "blink", "period": 500, "color": "#FFA000"},
    ]}}
    stored = {
        "apps": {"demo-layout": {"draft": layout, "published": layout, "revision": 9}},
        "plan": plan,
        "plan_revision": 7,
    }
    registered, released, watched = set(), set(), set()

    def register(key):
        registered.add(key)
        return lambda: released.add(key)

    async def subscribe(_hass, topic, _handler):
        return register(topic)

    def watch(_hass, entities, _handler):
        watched.update(entities)
        return register("entities")

    with (
        patch.object(Store, "data", stored),
        patch.object(runtime.mqtt, "async_subscribe", subscribe, create=True),
        patch.object(runtime.mqtt, "async_subscribe_connection_status", lambda *_: register("broker"), create=True),
        patch.object(runtime, "async_track_state_change_event", watch),
        patch.object(runtime, "async_track_time_interval", lambda _hass, _handler, delay: register(delay)),
        patch.object(runtime, "async_track_time_change", lambda *_, **__: register("minute")),
        patch.object(app, "_tick") as start_sync,
    ):
        await app.async_start()
        assert app.records == stored["apps"] and app.plan == plan and app.plan_revision == 7
        assert "binary_sensor.demo_door" in watched
        assert app.store.key == "tc002_control_center.existing-entry"
        assert "demo/clock/state/device" in registered
        start_sync.assert_called_once_with(None)
        await app.async_stop()
        assert registered == released and clock.requests == []


async def test_roadmap_layouts_and_package():
    from time import monotonic

    source_state = SimpleNamespace(state="1500", attributes={"unit_of_measurement": "W", "peak": 1900, "peak_unit": "W"})
    other = SimpleNamespace(state="200", attributes={"unit_of_measurement": "W"})
    states = {"sensor.pv": source_state, "sensor.house": other,
              "weather.home": SimpleNamespace(state="snowy", attributes={})}

    async def executor(func, *args):
        return func(*args)

    clock = Clock()
    app = runtime.ClockRuntime(SimpleNamespace(states=states, async_add_executor_job=executor),
                               SimpleNamespace(entry_id="roadmap", data={"uid": clock.uid}), clock)
    document = {
        "name": "Solar", "palette": "Night", "hide_when_zero": "sensor.pv",
        "duration_when": {"entity": "sensor.pv", "operator": "above", "threshold": "1000", "seconds": 25},
        "page_interval": 3, "weather_effect": "auto", "weather_entity": "weather.home",
        "regions": [{"id": "reading", "type": "text", "box": [0, 0, 52, 16], "entity": "sensor.pv",
                     "attribute": "peak", "operation": "subtract", "secondary_entity": "sensor.house",
                     "unit_auto": True, "scroll_mode": "bounce", "scroll_speed": 80, "scroll_hold": 500}],
        "pages": [{"name": "Akku", "regions": [{"id": "reading", "type": "text", "box": [0, 0, 52, 16], "text": "Akku",
                                              "entity": ""}]}],
    }
    app.palettes = {"Night": {"background": "#112233", "foreground": "#AABBCC", "accent": "#99F0EE"}}
    canonical = model.normalize_document(document)
    assert model.entity_ids(canonical) == set(states)
    payload = await app.async_layout_payload(app._app_page(canonical))
    layout = payload["layout"]
    assert layout["backgroundColor"] == "#112233" and layout["overlay"] == "snow"
    assert layout["regions"][0]["text"] == "1.7 kW"
    assert layout["regions"][0]["scroll"] == {"mode": "bounce", "speed": 80, "holdMs": 500}
    assert payload["durationMs"] == 25000
    key = "tc2-" + "a" * 24
    app.records = {key: {"draft": canonical, "published": canonical, "revision": 1}}
    app.online = True
    app._broker_connected = lambda: True
    app._mqtt_active = key
    assert app._update_page()
    app._page_started = monotonic() - 4
    assert app._update_page()
    second = await app.async_layout_payload(app._app_page(canonical, key))
    assert second["layout"]["regions"][0]["text"] == "Akku" and second["durationMs"] == 25000
    app._mqtt_active = "Date"
    assert app._update_page() and app._page_number == 0
    shared = await app.backup.async_export_package(key, {"warnings": [], "indicators": []}, False)
    backup = import_module("tc002_control_center.backup")
    inspection = backup.preview_file(shared, ())
    assert inspection["scope"] == "package" and inspection["app"] == "Solar"
    domains = {"sensor": iter(("sensor.pv", "sensor.house")), "weather": iter(("weather.home",))}
    choices = {row["key"]: next(domains[row["domain"]]) for row in inspection["references"]}
    _, restored = next(iter(backup.resolve_file(shared, choices)["apps"].items()))
    assert restored["draft"]["pages"] and restored["draft"]["regions"][0]["secondary_entity"]
    templates = import_module("tc002_control_center.templates")
    file = templates.from_document(canonical, states.get, kind="app", include_entities=True)
    resolved = templates.apply_choices(file, [row["source"] for row in file["bindings"]])[1]
    assert resolved == canonical
    print("PASS roadmap layout pages, attribute calculation, weather, palette and package round-trip")


def test_warning_hysteresis_and_cooldown():
    warning = import_module("tc002_control_center.warnings")
    definition = {"enabled": True, "entity": "sensor.number", "operator": "above", "threshold": "1200",
                  "clear_threshold": "1000", "cooldown": 10, "hold_seconds": 3, "end": "condition", "seconds": 5,
                  "clear_message": "OK"}
    evaluate = lambda state, previous, now: warning.evaluate(definition, previous, (str(state), ""), now)
    assert evaluate(1300, {}, 30) == {"matching_since": 30}
    assert evaluate(1300, {"matching_since": 30}, 33) == {"started": 33}
    assert evaluate(1100, {"started": 33, "ended": True}, 34) == {"started": 33, "ended": True}
    cleared = evaluate(990, {"started": 33, "ended": True}, 35)
    assert cleared == {"cooldown_until": 43, "cleared_at": 35}
    retry = evaluate(1400, cleared, 36)
    assert "started" not in evaluate(1400, retry, 42)
    assert evaluate(1400, retry, 43) == {"started": 43}


async def test_asset_registration_uses_manifest_version():
    registered = []
    version = json.loads((source / "manifest.json").read_text(encoding="utf-8"))["version"]

    async def register_paths(paths):
        registered.extend(paths)

    async def register_panel(_hass, **fields):
        registered.append(fields)

    async def ready(_hass):
        return True

    async def completed():
        pass

    def current_integration(_hass, domain):
        assert domain == source.name
        return SimpleNamespace(version=version)

    factory = lambda *_: SimpleNamespace(async_start=completed, async_stop=completed)
    fake_module("voluptuous", Required=lambda key: key, Optional=lambda key, **_: key,
                In=tuple, All=lambda *rules: rules, Range=lambda **bounds: bounds)
    fake_module("homeassistant.loader", async_get_loaded_integration=current_integration)
    fake_module("homeassistant.components.http", StaticPathConfig=lambda *fields: fields)
    fake_module("tc002_control_center.services", async_setup_services=lambda _: None, get_runtime=lambda _: None)
    helpers = sys.modules["homeassistant.helpers"]
    helpers.config_validation = SimpleNamespace(config_entry_only_config_schema=lambda _: {})
    components = sys.modules["homeassistant.components"]
    components.frontend = SimpleNamespace(async_remove_panel=lambda _, path: registered.append(path))
    components.panel_custom = SimpleNamespace(async_register_panel=register_panel)
    components.websocket_api = SimpleNamespace(
        websocket_command=lambda _: lambda fn: fn, require_admin=lambda fn: fn,
        async_response=lambda fn: fn, async_register_command=lambda *_: None,
    )
    components.mqtt.async_wait_for_mqtt_client = ready
    sys.modules["homeassistant.exceptions"].ConfigEntryNotReady = RuntimeError
    spec = spec_from_file_location("tc002_control_center.entrypoint", source / "__init__.py",
                                  submodule_search_locations=None)
    component = module_from_spec(spec)
    component.__package__ = "tc002_control_center"
    spec.loader.exec_module(component)
    async def unload_platforms(_entry, _platforms):
        return True

    async def forward_platforms(_entry, _platforms):
        pass

    hass = SimpleNamespace(
        http=SimpleNamespace(async_register_static_paths=register_paths),
        config_entries=SimpleNamespace(
            async_forward_entry_setups=forward_platforms, async_unload_platforms=unload_platforms,
        ),
    )
    entry = SimpleNamespace(data={"host": "clock"})
    with patch.object(component, "AwtrixClient") as client, patch.object(component, "ClockRuntime", factory):
        assert await component.async_setup(hass, {})
        assert await component.async_setup_entry(hass, entry)
        assert await component.async_unload_entry(hass, entry)
        client.return_value.request.assert_not_called()
    path, folder, cache = registered[0]
    assert path == f"/tc002-control-center-assets/{version}"
    assert Path(folder) == source / "frontend" and cache
    assert registered[1]["module_url"] == f"{path}/panel.js" and registered[1]["require_admin"]
    assert registered[2] == "tc002-control-center" and entry.runtime_data is None
    await test_config_entry_removal(component, hass)


async def test_config_entry_removal(component, hass):
    calls = []

    class RemovalClock(RotationClock):
        failure = None
        ignore_patch = False

        async def request(self, method, path, payload=None):
            calls.append((method, path, payload))
            if self.failure == (method, path):
                raise AwtrixError('offline', 'device not reachable')
            if self.ignore_patch and method == 'PATCH':
                return {'ok': True}
            return await super().request(method, path, payload)

    clock = RemovalClock()
    clock.settings['blockNavigation'] = True
    original_settings = clock.settings.copy()
    entry = SimpleNamespace(data={'host': 'clock', 'uid': clock.uid, 'username': 'reader', 'password': 'credential'}, options={})
    get_device = ('GET', 'device', None)
    get_settings = ('GET', 'settings', None)
    unlock = ('PATCH', 'settings', {'blockNavigation': False})

    with patch.object(component, 'AwtrixClient', return_value=clock) as factory:
        await component.async_remove_entry(hass, entry)
        assert not calls and clock.settings['blockNavigation'] is True
        entry.options['navigation_owned'] = True
        await component.async_remove_entry(hass, entry)
        factory.assert_called_once_with(None, 'clock', 'reader', 'credential')
        assert calls == [get_device, get_settings, unlock, get_settings]
        assert clock.settings == original_settings | {'blockNavigation': False}

        calls.clear()
        await component.async_remove_entry(hass, entry)
        assert calls == [get_device, get_settings]

        clock.settings['blockNavigation'] = True
        with patch.object(component._LOGGER, 'warning') as warning:
            calls.clear()
            clock.failure = ('GET', 'device')
            await component.async_remove_entry(hass, entry)
            assert calls == [get_device] and clock.settings['blockNavigation'] is True
            assert 'Display → App rotation' in warning.call_args.args[0] and warning.call_args.args[1] == 'offline'

            calls.clear()
            clock.failure = ('PATCH', 'settings')
            await component.async_remove_entry(hass, entry)
            assert calls == [get_device, get_settings, unlock] and warning.call_args.args[1] == 'offline'

            calls.clear()
            clock.failure = None
            entry.data['uid'] = 'another-device'
            await component.async_remove_entry(hass, entry)
            assert calls == [get_device] and warning.call_args.args[1] == 'wrong_device'

            calls.clear()
            entry.data['uid'] = clock.uid
            clock.ignore_patch = True
            await component.async_remove_entry(hass, entry)
            assert calls == [get_device, get_settings, unlock, get_settings] and warning.call_args.args[1] == 'protocol'


if __name__ == '__main__':
    asyncio.run(test_runtime(test_model()))
    asyncio.run(test_rotation())
    asyncio.run(test_native_indicators())
    asyncio.run(test_schedule())
    asyncio.run(test_schedule_clock_changes())
    asyncio.run(test_app_visibility_conditions())
    asyncio.run(test_rotation_on_entity_date())
    asyncio.run(test_duration_and_warnings(test_model()))
    asyncio.run(test_separate_channels())
    asyncio.run(test_display_off_and_actions())
    asyncio.run(test_notification_editor())
    asyncio.run(test_motion_power())
    asyncio.run(test_inputs())
    asyncio.run(test_kitchen_timer_feedback())
    asyncio.run(test_diagnostics_recovery())
    asyncio.run(test_layout_files(test_model()))
    asyncio.run(test_full_backup(test_model()))
    test_icon_payload()
    test_element_background_and_animated_icon()
    test_layout_animations()
    test_localization()
    test_region_rules()
    test_large_fonts_and_template_gallery()
    test_ready_apps_and_retired_rotation()
    test_text_value_gradient()
    test_background_gradients()
    test_separator_line()
    asyncio.run(test_charts())
    asyncio.run(test_app_configuration())
    asyncio.run(test_dashboard_recovery())
    asyncio.run(test_interrupted_device_changes_and_screen())
    asyncio.run(test_native_import_and_upload())
    asyncio.run(test_pilot_storage_startup())
    asyncio.run(test_connection_reconfiguration())
    asyncio.run(test_roadmap_layouts_and_package())
    test_warning_hysteresis_and_cooldown()
    asyncio.run(test_asset_registration_uses_manifest_version())
    print('PASS backend behavior, pilot storage startup, and versioned Home Assistant panel setup')
