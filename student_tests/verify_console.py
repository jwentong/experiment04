"""用真实浏览器操作教师操作台，保存状态与截图；仅启动和停止本脚本的服务。"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def main():
    output = Path('evidence')
    output.mkdir(exist_ok=True)
    address = 'http://127.0.0.1:8040'
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', 8040)) == 0:
            raise RuntimeError('8040已有服务，未改动该服务；请先选择空闲实验环境')
    checkpoints = []
    errors = []
    with (output / 'console_server.log').open('w', encoding='utf-8') as logfile:
        process = subprocess.Popen([sys.executable, '-u', '-m', 'src.server'],
                                   stdout=logfile, stderr=logfile,
                                   env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError('操作台服务启动失败')
                try:
                    with urlopen(address + '/api/state', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError('操作台服务未就绪')
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel='msedge', headless=True)
                page = browser.new_page(viewport={'width': 1440, 'height': 1100}, device_scale_factor=1)
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(address)
                page.wait_for_function("document.getElementById('stats').textContent.includes('时间')")

                def click(label):
                    with page.expect_response(lambda r: r.url.endswith('/api/event')) as pending:
                        page.get_by_role('button', name=label, exact=True).click()
                    assert pending.value.status == 200
                    assert page.locator('#error').inner_text() == ''
                    return pending.value.json()

                def state():
                    result = page.request.get(address + '/api/state')
                    assert result.status == 200
                    return result.json()

                def dial(user, digits):
                    page.locator('#user').select_option(user)
                    click('摘机 / 应答')
                    page.locator('#digits').fill(digits)
                    page.get_by_role('button', name='拨号', exact=True).click()
                    page.wait_for_function(
                        "number => [...document.querySelectorAll('#calls tr')].some(r => "
                        "r.textContent.includes(number) && (r.textContent.includes('RINGING') || "
                        "r.textContent.includes('NO_TRUNK')))", arg=digits)

                def checkpoint(name, image_name):
                    snapshot = state()
                    checkpoints.append({'name': name, 'snapshot': snapshot, 'screenshot': image_name})
                    page.screenshot(path=str(output / image_name), full_page=True)
                    return snapshot

                def external(call_id, label):
                    row = page.locator('#calls tr').filter(has=page.locator('td:first-child', has_text=call_id))
                    with page.expect_response(lambda r: r.url.endswith('/api/event')) as pending:
                        row.get_by_role('button', name=label, exact=True).click()
                    assert pending.value.status == 200

                dial('1001', '1002')
                page.locator('#user').select_option('1002')
                click('摘机 / 应答')
                local = checkpoint('本地应答', 'console_local_connected.png')
                assert local['calls'][0]['state'] == 'CONNECTED'
                click('推进1秒')
                page.locator('#user').select_option('1001')
                click('挂机')
                local = checkpoint('本地1000ms话单及对端等待挂机', 'console_local_cdr.png')
                assert local['records'][0]['duration_ms'] == 1000
                assert local['waiting'] == ['1002'] and local['hooks']['1002'] == 1
                page.locator('#user').select_option('1002')
                assert click('挂机')['waiting'] == []

                click('重置')
                dial('1001', '9001')
                external('C1', '模拟外线应答')
                dial('1002', '9002')
                external('C2', '模拟外线应答')
                dial('1003', '9003')
                exhausted = checkpoint('中继耗尽保留两通已接通呼叫', 'console_trunk_exhaustion.png')
                assert exhausted['stats']['active'] == 2 and exhausted['stats']['trunks_used'] == 2
                assert exhausted['calls'][2]['reason'] == 'NO_TRUNK'
                assert all(c['state'] == 'CONNECTED' for c in exhausted['calls'][:2])
                external('C1', '外线挂机')
                page.locator('#user').select_option('1003')
                click('挂机')
                dial('1003', '9004')
                external('C4', '模拟外线应答')
                reused = checkpoint('释放后新呼叫复用T1', 'console_trunk_reuse.png')
                assert reused['calls'][3]['trunk'] == 'T1'
                assert reused['calls'][3]['state'] == 'CONNECTED'
                assert reused['owners']['trunk:T2'] == 'C2'
                assert not errors, errors
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)
    (output / 'console_verification.json').write_text(
        json.dumps({'checkpoints': checkpoints, 'page_errors': errors, 'passed': True},
                   ensure_ascii=False, indent=2), encoding='utf-8')
    print('Browser console verification passed: local 1000ms, waiting onhook, trunk exhaustion, T1 reuse; 0 page errors.')


if __name__ == '__main__':
    main()
