"""Exercise backup scopes and journal recovery against the simulated clock."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace

from backend_checks import AwtrixError, RotationClock, Store, model, runtime, schedule, test_model, time_config
from tc002_control_center import backup


class States(dict):
    def async_all(self):
        return list(self.values())


class BackupClock(RotationClock):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.offline = False
        self.fail_request = None
        self.fail_indicator_off = False
        self.other_apps = []
        self.delete_retains = False
        self.delete_missing = False
        self.clock_face = 'sheet'
        self.indicators = [
            {'on': True, 'color': '#AA3377', 'blinkMs': 250, 'fadeMs': 0},
            {'on': False, 'color': '#FFAA00', 'blinkMs': 0, 'fadeMs': 900},
            {'on': True, 'color': '#FFFFFF', 'blinkMs': 0, 'fadeMs': 0},
        ]

    def rows(self):
        rows = [row | {'config': True} if row['name'] == 'Time' else row for row in super().rows()]
        return rows + [{'name': key, 'origin': 'pushed', 'present': True, 'enabled': True, 'inLoop': True}
                       for key in self.apps] + self.other_apps

    async def request(self, method, path, payload=None):
        self.calls.append((method, path, deepcopy(payload)))
        if self.offline or self.fail_request == (method, path):
            raise AwtrixError('offline', 'Interrupted transfer')
        if path == 'device' and method == 'GET':
            return (await super().request(method, path)) | {'indicators': deepcopy(self.indicators)}
        if method == 'DELETE' and path.startswith('apps/'):
            if self.delete_retains:
                return {'ok': True}
            if self.delete_missing:
                self.apps.pop(path.split('/')[-1], None)
                raise AwtrixError('rejected', 'The app is already absent', status=404)
        if path == 'apps/builtin/Time/config':
            if method == 'GET':
                return time_config(self.clock_face)
            assert method == 'PATCH'
            self.clock_face = payload['clockFace']
            return {'ok': True}
        if path.startswith('indicators/'):
            row = self.indicators[int(path[-1]) - 1]
            if method == 'DELETE':
                row.update(on=False, color='#000000', blinkMs=0, fadeMs=0)
            else:
                assert method == 'PUT'
                if self.fail_indicator_off and path.endswith('/2') and payload['color'] is None:
                    raise AwtrixError('offline', 'Indicator shutoff interrupted')
                row.update(on=payload['color'] is not None, color=payload['color'] or row['color'],
                           blinkMs=payload['blinkMs'], fadeMs=payload['fadeMs'])
            return {'ok': True}
        return await super().request(method, path, payload)

    def writes(self):
        return [(method, path) for method, path, _ in self.calls if method != 'GET']


async def new_runtime(entry_id):
    async def executor(function, *args):
        return function(*args)

    def update_entry(entry, *, options):
        entry.options = options

    clock = BackupClock()
    co2 = SimpleNamespace(entity_id='sensor.co2', state='925', attributes={'unit_of_measurement': 'ppm'})
    hass = SimpleNamespace(states=States({co2.entity_id: co2}), async_add_executor_job=executor,
                           config_entries=SimpleNamespace(async_update_entry=update_entry))
    entry = SimpleNamespace(entry_id=entry_id, data={'uid': clock.uid}, options={})
    app = runtime.ClockRuntime(hass, entry, clock)
    app._entity_changed = app._warning_tick = lambda _: None
    return app, clock


def choices_for(preview):
    return {ref['key']: ref['suggestion'] for ref in preview['references']}


async def expect_awtrix_error(awaitable, code):
    try:
        await awaitable
    except AwtrixError as err:
        assert err.code == code
    else:
        raise AssertionError(f'Operation succeeded despite {code}')


async def expect_offline(awaitable):
    await expect_awtrix_error(awaitable, 'offline')


async def check_configuration_backup():
    app, clock = await new_runtime('configuration-backup')
    layout = test_model()
    published = (await app.async_save(layout))['key']
    await app.async_publish(published, 1)
    await app.async_save_template(layout, None, [])
    await app.async_save_icon({'name': 'Blue', 'width': 1, 'height': 1, 'pixels': [0x00FF]})

    clock.calls.clear()
    clock.offline = True
    offline = await app.backup.async_export(True)
    assert offline['version'] == 2 and offline['config']['native'] is None
    assert [(method, path) for method, path, _ in clock.calls] == [('GET', 'device')]
    preview = await app.backup.async_preview(offline)
    assert preview['scope'] == 'configuration' and preview['manual_indicators'] == 0
    assert [preview['counts'][kind] for kind in ('published', 'templates', 'icons')] == [1, 1, 1]
    choices = choices_for(preview)
    await expect_offline(app.backup.async_restore(offline, choices))
    assert app.backup.pending is None and app.records[published]['published'] == layout

    clock.offline = False
    clock.calls.clear()
    local = await app.backup.async_export(True, include_native=False)
    assert not clock.calls and local['config'] == offline['config']
    clock.fail_request = ('GET', 'apps/builtin/Time/config')
    partial = await app.backup.async_export(True)
    assert partial['config'] == local['config']
    clock.fail_request = None

    interrupted = (await app.async_save(layout | {'name': 'Draft while offline'}))['key']
    clock.fail_request = ('PUT', f'apps/pushed/{interrupted}')
    await expect_offline(app.async_publish(interrupted, 1))
    assert app.records[interrupted]['operation'] == 'publish'
    clock.calls.clear()
    staged = await app.backup.async_export(True)
    assert not clock.calls and staged['config']['native'] is None
    assert staged['config']['apps'][interrupted]['published'] is None
    assert staged['config']['apps'][interrupted]['draft']['name'] == 'Draft while offline'
    clock.fail_request = None
    await app.async_publish(interrupted, 1)

    clock.clock_face, clock.power = 'ring', False
    clock.settings['brightness'] = 35
    clock.order.append('External')
    native_start = deepcopy((clock.settings, clock.power, clock.order, clock.disabled, clock.clock_face, clock.indicators))
    clock.calls.clear()
    clock.fail_request = ('PUT', f'apps/pushed/{published}')
    await expect_offline(app.backup.async_restore(offline, choices))
    assert app.backup.pending and interrupted not in clock.apps
    assert app.backup.pending['target']['native'] is None and app.backup.pending['before']['native'] is None
    pending_export = await app.backup.async_export(True)
    assert pending_export['config']['native'] is None and pending_export['config']['apps'][interrupted]['published']
    clock.fail_request = None
    await app.backup.async_resume()
    assert not app.backup.pending and app.backup.previous['native'] is None
    assert list(app.records) == [published] and interrupted not in clock.apps
    assert native_start == (clock.settings, clock.power, clock.order, clock.disabled, clock.clock_face, clock.indicators)
    clock.settings['brightness'] = 45
    await app.backup.async_rollback()
    assert interrupted in clock.apps and interrupted in app.records and clock.settings['brightness'] == 45
    assert all(path.startswith(('apps/pushed/', 'apps/tc2-')) for _, path in clock.writes())


async def check_indicators_and_legacy_journal():
    app, clock = await new_runtime('indicator-backup')
    await app.async_save_plan(schedule.default_plan() | {'indicators': {'3': {'enabled': True, 'rules': [
        {'entity': 'sensor.co2', 'operator': 'above', 'threshold': '800', 'power': True,
         'effect': 'fade', 'period': 900, 'color': '#FF5044'},
    ]}}}, 0)
    source = await app.backup.async_export(True)
    native = source['config']['native']
    saved = deepcopy(clock.indicators)
    assert native['manual_indicators'] == {'1': saved[0], '2': saved[1]}
    preview = await app.backup.async_preview(source)
    assert preview['scope'] == 'complete' and preview['manual_indicators'] == 2
    choices = choices_for(preview)
    inconsistent = deepcopy(source)
    inconsistent['config']['native']['manual_indicators']['3'] = saved[2]
    try:
        await app.backup.async_preview(inconsistent)
    except model.InvalidLayout:
        pass
    else:
        raise AssertionError('Accepted manual state for an indicator controlled by rules')

    clock.indicators[0] = {'on': False, 'color': '#000000', 'blinkMs': 1000, 'fadeMs': 0}
    clock.indicators[1] = {'on': True, 'color': '#22BB44', 'blinkMs': 100, 'fadeMs': 0}
    clock.indicators[2]['color'] = '#DD0099'
    before = deepcopy(clock.indicators)
    clock.fail_indicator_off = True
    await expect_offline(app.backup.async_restore(source, choices))
    assert app.backup.pending and clock.indicators[0] == saved[0] and clock.indicators[1]['on']
    app.backup = backup.BackupManager(app)
    await app.backup.async_start()
    assert app.backup.pending
    clock.calls.clear()
    clock.fail_indicator_off = False
    await app.backup.async_resume()
    assert clock.writes() == [('PUT', 'indicators/2')]
    assert clock.indicators == saved[:2] + before[2:]
    await app.backup.async_rollback()
    assert clock.indicators == before and ('DELETE', 'indicators/1') in clock.writes()

    legacy = deepcopy(source)
    legacy['version'] = 1
    del legacy['config']['native']['manual_indicators']
    assert (await app.backup.async_preview(legacy))['manual_indicators'] == 0
    clock.settings['brightness'] = 37
    clock.fail_request = ('PATCH', 'settings')
    await expect_offline(app.backup.async_restore(legacy, choices))
    old_store = Store.backups['tc002_control_center.indicator-backup.backup']
    for snapshot in (old_store['pending']['before'], old_store['pending']['target']):
        del snapshot['native']['manual_indicators']
    app.backup = backup.BackupManager(app)
    await app.backup.async_start()
    clock.fail_request = None
    clock.calls.clear()
    await app.backup.async_resume()
    assert clock.settings['brightness'] == 128 and clock.indicators == before
    await app.backup.async_rollback()
    assert clock.settings['brightness'] == 37 and clock.indicators == before
    assert not any(path.startswith('indicators/') for _, path in clock.writes())


async def check_navigation_lock_ownership():
    app, clock = await new_runtime('backup-navigation')
    app.entry.options = {'other_option': True}
    clock.settings['blockNavigation'] = True
    source = await app.backup.async_export(True)
    await app.backup.async_restore(source, {})
    assert app.entry.options == {'other_option': True}, 'The existing lock belongs to another source'

    clock.settings['blockNavigation'] = False
    await app.backup.async_restore(source, {})
    assert clock.settings['blockNavigation'] is True
    assert app.entry.options == {'other_option': True, 'navigation_owned': True}
    await app.backup.async_rollback()
    assert clock.settings['blockNavigation'] is False and app.entry.options['navigation_owned'] is False

    legacy = deepcopy(source)
    legacy['version'] = 1
    legacy_native = legacy['config']['native']
    for field in ('manual_indicators', 'builtin_configs'):
        del legacy_native[field]
    del legacy_native['settings']['blockNavigation']
    clock.settings['brightness'] = 80
    await app.backup.async_restore(legacy, {})
    assert clock.settings['brightness'] == 128 and clock.settings['blockNavigation'] is False
    assert 'blockNavigation' not in app.backup.previous['native']['settings']
    clock.settings['blockNavigation'] = True
    clock.clock_face = 'ring'
    await app.backup.async_rollback()
    assert clock.settings['brightness'] == 80 and clock.settings['blockNavigation'] is True
    assert clock.clock_face == 'ring' and app.entry.options['navigation_owned'] is False


async def check_rollback_after_enabling_indicator_rules():
    app, clock = await new_runtime('backup-indicator-ownership')
    manual = deepcopy(clock.indicators[0])
    plan = schedule.default_plan() | {'indicators': {'1': {'enabled': True, 'rules': [
        {'entity': 'sensor.co2', 'operator': 'above', 'threshold': '800', 'power': True,
         'effect': 'fade', 'period': 900, 'color': '#FF5044'},
    ]}}}
    await app.async_save_plan(plan, 0)
    shared = await app.backup.async_export(True)
    assert '1' not in shared['config']['native']['manual_indicators']
    await app.async_save_plan(schedule.default_plan(), 1)
    choices = choices_for(await app.backup.async_preview(shared))
    await app.backup.async_restore(shared, choices)
    await app._apply_indicator_rules()
    assert clock.indicators[0] == {'on': True, 'color': '#FF5044', 'blinkMs': 0, 'fadeMs': 900}
    assert app.backup.previous['native']['manual_indicators']['1'] == manual
    await app.backup.async_rollback()
    assert not app.plan['indicators'] and clock.indicators[0] == manual


async def check_managed_app_mutations():
    app, clock = await new_runtime('delete-managed-only')
    layout = test_model()
    key = (await app.async_save(layout))['key']
    clock.other_apps = [{'name': key, 'origin': 'script', 'present': True}]
    await expect_awtrix_error(app.async_publish(key, 1), 'app_collision')
    assert not clock.writes() and not app.records[key].get('operation')

    clock.other_apps = [{'name': key, 'origin': None, 'present': False, 'slot': 4}]
    await app.async_publish(key, 1)
    assert key in clock.apps
    clock.apps.pop(key)
    clock.other_apps = [{'name': key, 'origin': 'script', 'present': True}]
    clock.calls.clear()
    await expect_awtrix_error(app.async_delete(key, 2), 'app_collision')
    assert not app.records[key].get('operation')
    result = await app.async_sync_now()
    assert result['error']['code'] == 'app_collision' and not clock.writes()

    clock.other_apps = [{'name': key, 'present': True}]
    await expect_awtrix_error(app.async_delete(key, 2), 'protocol')
    assert key in app.records and not clock.writes()

    clock.other_apps = []
    await app.async_publish(key, 2)
    clock.delete_retains = True
    await expect_awtrix_error(app.async_delete(key, 3), 'protocol')
    assert app.records[key]['operation'] == 'delete' and key in clock.apps
    clock.delete_retains = False
    clock.delete_missing = True
    await app.async_sync_now()
    assert key not in app.records and key not in clock.apps

    reserved = (await app.async_save(layout))['key']
    await app.async_publish(reserved, 1)
    clock.apps.pop(reserved)
    clock.other_apps = [{'name': reserved, 'origin': None, 'present': False, 'slot': 4}]
    clock.calls.clear()
    await app.async_delete(reserved, 2)
    assert reserved not in app.records and not clock.writes()
    assert any(row['name'] == reserved and row['present'] is False for row in app.inventory)


async def check_restore_collision_guards():
    app, clock = await new_runtime('restore-managed-only')
    layout = test_model()
    empty = await app.backup.async_export(True, include_native=False)
    key = (await app.async_save(layout))['key']
    draft = await app.backup.async_export(True, include_native=False)
    draft_choices = choices_for(await app.backup.async_preview(draft))
    clock.other_apps = [{'name': key, 'origin': 'script', 'present': True}]
    await expect_awtrix_error(app.backup.async_restore(draft, draft_choices), 'app_collision')
    assert not app.backup.pending and not clock.writes()

    clock.other_apps = []
    await app.async_publish(key, 1)
    payload = clock.apps.pop(key)
    clock.other_apps = [{'name': key, 'origin': 'script', 'present': True}]
    clock.calls.clear()
    await expect_awtrix_error(app.backup.async_restore(empty, {}), 'app_collision')
    assert not app.backup.pending and not clock.writes()

    clock.other_apps = []
    clock.apps[key] = payload
    clock.fail_request = ('DELETE', f'apps/{key}')
    await expect_offline(app.backup.async_restore(empty, {}))
    assert app.backup.pending
    clock.fail_request = None
    clock.apps.pop(key)
    clock.other_apps = [{'name': key, 'origin': 'script', 'present': True}]
    clock.calls.clear()
    await expect_awtrix_error(app.backup.async_resume(), 'app_collision')
    assert key in app.records and not clock.writes()
    clock.other_apps = []
    await app.backup.async_resume()
    assert key not in app.records and not clock.writes()


async def check_legacy_weekly_plan_limit():
    app, clock = await new_runtime('legacy-weekly-plan-limit')
    rules = [{'id': f'window-{index}', 'kind': 'app', 'app': 'Date',
              'days': [4], 'at': '22:00', 'until': '06:00'}
             for index in range(schedule.MAX_WEEKLY_RULES + 1)]
    app.plan['rules'] = rules
    exported = await app.backup.async_export(True, include_native=False)
    assert exported['config']['plan']['rules'] == rules
    try:
        await app.backup.async_restore(exported, {})
    except schedule.InvalidSchedule as error:
        assert str(schedule.MAX_WEEKLY_RULES) in str(error)
    else:
        raise AssertionError('restored a weekly plan above the rule limit')
    assert app.plan['rules'] == rules and not clock.calls and app.backup.pending is None
    exported['config']['plan']['rules'].pop()
    preview = await app.backup.async_preview(exported)
    assert preview['counts']['plans'] == schedule.MAX_WEEKLY_RULES


if __name__ == '__main__':
    asyncio.run(check_configuration_backup())
    asyncio.run(check_indicators_and_legacy_journal())
    asyncio.run(check_navigation_lock_ownership())
    asyncio.run(check_rollback_after_enabling_indicator_rules())
    asyncio.run(check_managed_app_mutations())
    asyncio.run(check_restore_collision_guards())
    asyncio.run(check_legacy_weekly_plan_limit())
    print('PASS backup scopes, legacy files, indicator rollback, navigation ownership and app collision guards')
