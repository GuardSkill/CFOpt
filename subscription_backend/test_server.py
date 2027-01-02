import copy
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import server


class BuilderTests(unittest.TestCase):
    def test_console_forms_are_protected_and_standalone_nodes_survive_rendering(self):
        config = dict(admin_password='example', subscription_token='test', node_uri='vless://test',
                      hosts=[], sources=[], usage_url='', custom_subscription=dict(nodes=[],
                      standalone_nodes=[dict(name='Test <node>', protocol='vless',
                                             server='example.org', port=443, uuid='example')]))
        with tempfile.TemporaryDirectory() as folder, patch.object(server,'ROOT',Path(folder)), \
                patch.dict(server.os.environ, {'CFOPT_PROBE_BIN':'test'}):
            page = server.custom_admin_page(config)
            for marker in ('standalone-import-btn', 'export-standalone-0', 'standalone-node-add',
                           'custom-node-add', 'value="probe"', 'Test &lt;node&gt;'):
                self.assertIn(marker, page)
            self.assertNotIn('Test <node>', page)
            for rendered in (page,server.admin_page(config)):
                self.assertEqual(rendered.count('<form '),rendered.count('name="csrf_token"'))
                self.assertIn('id="diagnostics"', rendered)
                self.assertIn('/admin.js',rendered)


    def test_route_quality_is_local_fresh_and_diversified(self):
        rows = [{'城市':'SG [PK#01]'}, {'城市':'TW [CD#01]'}]
        with tempfile.TemporaryDirectory() as folder, patch.object(server,'ROOT',Path(folder)):
            path = Path(folder)/'route-quality.json'
            data = dict(timestamp=time.time(), rows=[
                dict(server=f'1.1.1.{i+1}', country=cc, port=443, ms=500+i)
                for i,cc in enumerate(['JP']*12+['KR']*9+['SG']*10)])
            path.write_text(json.dumps(data))
            self.assertEqual(server.quality_rows({'name':'CMCC_BJ'},rows),rows)
            result = server.quality_rows({'name':'CTC_CD'},rows)
            peak = [r['城市'][:2] for r in result if 'PK#' in r['城市']]
            self.assertEqual(len(peak),10)
            self.assertEqual(set(peak),{'JP','KR','SG'})
            self.assertEqual(result[-1],rows[-1])
            self.assertEqual(len(result),28)
            data['timestamp'] -= 22000
            path.write_text(json.dumps(data))
            self.assertEqual(server.quality_rows({'name':'CTC_CD'},rows),rows)

    def test_jp_ws_substitution_is_local_and_preserves_peak(self):
        rows = [{'城市': 'JP [PK#01]'}, {'城市': 'JP [CD#01]', '下载速度(MB/s)': '23'}, {'城市': 'HK'}]
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)):
            snapshot = Path(folder) / 'jp-ws.json'
            data = dict(timestamp=time.time(),rows=[
                dict(server=ip,port=443,region='NRT') for ip in
                ('127.0.0.1','1.1.1.1','1.1.1.2','1.1.1.1','8.8.8.8')])
            snapshot.write_text(json.dumps(data))
            self.assertEqual(server.verified_jp({'name':'CMCC_BJ'}, rows), (rows, None))
            result, status = server.verified_jp({'name':'CTC_CD'}, rows)
            self.assertEqual(status['prefixes'], 2)
            self.assertEqual(result[0], rows[0])
            self.assertEqual(result[-1], rows[-1])
            self.assertEqual([v['IP地址'] for v in result[1:-1]], ['1.1.1.1','8.8.8.8','1.1.1.2'])
            data['timestamp'] -= 90000
            snapshot.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                server.verified_jp({'name':'CTC_CD'}, rows)

    def test_ws_chain_distributes_only_healthy_exits(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)), patch.object(
                server, 'proxyip_pool',return_value=({'JP':['1.1.1.1:443','1.1.1.2:443','8.8.8.8:443']},False)):
            (Path(folder)/'jp-exit-quarantine.json').write_text(json.dumps(
                dict(until=time.time()+60, addresses=['1.1.1.2:443'])))
            ordinary = [{'name':f'🇯🇵 JP [CD#{i} WS] [CTC_CD] #{i}', 'ws-opts':{'path':'/ws?ed=2560'}} for i in range(3)]
            result, _ = server.add_chains({'proxyip_enabled':True},ordinary)
            self.assertEqual([r['ws-opts']['path'] for r in result[1::2]],
                ['/ws/proxyip='+v+':443?ed=2560' for v in ['1.1.1.1','8.8.8.8','1.1.1.1']])

    def test_random_ws_path_preserves_transport_parameters(self):
        suffix = '/ranking/out.html/proxyip=1.1.1.1:443,8.8.8.8:8443?ed=2560&x=1'
        paths = [server.random_ws_path(suffix) for _ in range(40)]
        self.assertGreater(len(set(paths)), 1)
        for path in paths:
            self.assertTrue(path.endswith(suffix))
            prefix = path[:-len(suffix)]
            self.assertIn(len(prefix.strip('/').split('/')), (1, 2, 3))
        self.assertNotIn('//', server.random_ws_path('/?ed=2560'))

    def test_subscription_link_origin_validation(self):
        c = {'subscription_token': 'secret&x', 'public_base_url': 'https://sub.example/'}
        links = server.subscription_links(c)
        self.assertEqual(links['自动/默认订阅'], 'https://sub.example/admin/sub/secret%26x/AUTO/pools')
        self.assertTrue(links['移动订阅'].endswith('/CMCC/pools'))
        for value in ['javascript:alert(1)', 'https://user:pass@sub.example', 'https://sub.example/path', 'https://sub.example?x=1']:
            with self.assertRaises(ValueError):
                server.public_base_url(value)

    def test_admin_origin_allows_configured_public_reverse_proxy_origin(self):
        c = {'public_base_url': 'https://net.deepdns.dpdns.org'}
        self.assertTrue(server.allowed_admin_origin(c, 'https://net.deepdns.dpdns.org', '192.168.0.122:19090'))
        self.assertTrue(server.allowed_admin_origin(c, 'http://192.168.0.122:19090', '192.168.0.122:19090'))
        self.assertTrue(server.allowed_admin_origin(c, 'http://192.168.0.122', '192.168.0.122:19090'))
        self.assertFalse(server.allowed_admin_origin(c, 'https://evil.example', '192.168.0.122:19090'))
        self.assertFalse(server.allowed_admin_origin(c, 'javascript:alert(1)', '192.168.0.122:19090'))
        c['admin_allowed_origins'] = ['https://usage.deepdns.dpdns.org']
        self.assertTrue(server.allowed_admin_origin(c, 'https://usage.deepdns.dpdns.org', '192.168.0.122:19090'))

    def test_all_default_ini_pools_with_real_chain_names(self):
        codes = ['DE', 'GB', 'HK', 'JP', 'KR', 'SG', 'TW', 'US']
        ordinary = [{'name': f'{server.FLAGS[c]} {c} [CD#01 20MB/s]', 'servername': 'a.example',
                     'ws-opts': {'path': '/ranking/out.html?ed=2560&x=1', 'headers': {'Host': 'a.example'}}} for c in codes]
        ordinary.append({'name': '🇸🇬 SG [PK#01 10.0MB/s]', 'servername': 'a.example',
                         'ws-opts': {'path': '/ranking/out.html?ed=2560&x=1', 'headers': {'Host': 'a.example'}}})
        text = '\n'.join('8.8.8.8:443#' + c for c in ['IE', 'AT', 'HK', 'JP', 'KR', 'SG', 'TW', 'US'])
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)), patch.object(server, 'fetch', return_value=text.encode()):
            nodes, stats = server.add_chains({'proxyip_enabled': True}, ordinary)
            self.assertEqual(stats['chain_nodes'], 10)
            for n in nodes:
                if '↪' in n['name'] or '→' in n['name']:
                    self.assertEqual(n['ws-opts']['path'], '/ranking/out.html/proxyip=8.8.8.8:443?ed=2560&x=1')
            ini = (Path(__file__).resolve().parent.parent / 'CFOpt_Subconverter_lite_cmliussss.ini').read_text(encoding='utf-8')
            routing = server.compile_ini(ini, lambda url: 'DOMAIN-SUFFIX,example.com')
            groups, empty = server.make_groups(routing['definitions'], nodes)
            self.assertEqual(empty, [])
            by_name = {g['name']: g['proxies'] for g in groups}
            self.assertEqual(by_name['Peak Pool'], [ordinary[-1]['name']])
            self.assertEqual(by_name['Peak Proxy'], [n['name'] for n in nodes if '↪ [PK#' in n['name']])
            for group in ('Twitter', 'Steam', 'Discord'):
                self.assertIn('Peak Pool', by_name[group])
                self.assertIn('JP Pool', by_name[group])
            for g in groups:
                if 'Pool' in g['name'] or '↪' in g['name']:
                    self.assertTrue(any(n['name'] in g['proxies'] for n in nodes), g['name'])
            self.assertEqual(len(set(n['name'] for n in nodes)), len(nodes))
            self.assertEqual(next(g for g in groups if g['name'] == 'Polymarket DE + IE Pool')['proxies'], [n['name'] for n in nodes if 'DE →' in n['name'] and 'IE [' in n['name']])
            self.assertEqual(next(g for g in groups if g['name'] == 'OKX HK Pool')['proxies'], [n['name'] for n in ordinary if 'HK [' in n['name']])
            self.assertEqual(next(g for g in groups if g['name'] == 'OKX HK Proxy ↪')['proxies'], [n['name'] for n in nodes if 'HK ↪' in n['name']])

    def test_proxyip_pool_filter_and_last_good(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            with patch.object(server, 'fetch', return_value=b'127.0.0.1:443#JP\n8.8.8.8:443#JP\n8.8.8.8:443#JP\n1.1.1.1:443#JP\ninvalid#HK'):
                pool, stale = server.proxyip_pool({'proxyip_per_country': 1})
                self.assertEqual(pool, {'JP': ['8.8.8.8:443']})
                self.assertFalse(stale)
            with patch.object(server, 'fetch', side_effect=OSError()):
                pool, stale = server.proxyip_pool({})
                self.assertTrue(stale)
                self.assertEqual(pool, {'JP': ['8.8.8.8:443']})
    def setUp(self):
        server.USAGE_CACHE.clear()
        server.USAGE_RETRY_AFTER.clear()
        self.c = {'node_uri': 'vless://test-id@a.example:443?security=tls&type=ws&path=%2Fws%3Fed%3D2560&ech=cloudflare-ech.com',
                  'usage_url': 'https://usage.example/', 'hosts': [{'name': 'a.example'}, {'name': 'b.example'}],
                  'sources': [{'name': 'Mobile', 'url': 'https://mobile.example/', 'isp': 'CMCC', 'default': True},
                              {'name': 'Telecom', 'url': 'https://telecom.example/', 'isp': 'CTC', 'default': True}]}

    def test_account_total_not_host_usage(self):
        with patch.object(server, 'fetch', return_value=b'{"total":90000,"max":100000}'):
            weights, dynamic = server.host_weights(self.c)
            self.assertFalse(dynamic)
            self.assertEqual([w for _, w in weights], [1, 1])

    def test_high_usage_excluded_and_stale_ignored(self):
        usage = {'hosts': {'a.example': {'used': 90, 'limit': 100, 'updated_at': time.time()},
                           'b.example': {'used': 10, 'limit': 100, 'updated_at': time.time()}}}
        with patch.object(server, 'fetch', return_value=json.dumps(usage).encode()):
            weights, dynamic = server.host_weights(self.c)
            self.assertTrue(dynamic)
            self.assertEqual(weights[0][1], 0)
            self.assertGreater(weights[1][1], 0)
        usage['hosts']['a.example']['updated_at'] = 1
        server.USAGE_CACHE.clear()
        with patch.object(server, 'fetch', return_value=json.dumps(usage).encode()):
            weights, _ = server.host_weights(self.c)
            self.assertEqual(weights[0][1], 1)

    def test_routes_groups_and_tls(self):
        template = {'proxies': [{'name': 'JP old'}, {'name': 'HK old'}],
                    'proxy-groups': [{'name': 'Proxy', 'proxies': ['JP old', 'HK old', 'DIRECT']},
                                     {'name': 'JP Pool', 'proxies': ['JP old']}], 'rules': ['MATCH,Proxy']}
        mobile = 'IP地址,端口,城市,TLS\n1.1.1.1,443,JP [BJ#01],true\n1.0.0.1,443,HK [BJ#01],true\n'
        telecom = 'IP地址,端口,城市,TLS\n8.8.8.8,443,JP [CD#01],true\nopenai.com,2096,SG [CD#01],true\ninvalid host,443,SG [CD#02],true\n'
        def fetch(url, ttl=300):
            return ({'https://usage.example/': '{}', 'https://mobile.example/': mobile,
                     'https://telecom.example/': telecom}[url]).encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'template.json').write_text(json.dumps(template))
            with patch.object(server, 'ROOT', root), patch.object(server, 'fetch', fetch):
                result, status = server.build(self.c, 'CMCC')
                self.assertEqual(status['sources'], ['Mobile'])
                self.assertEqual(len(result['proxies']), 2)
                self.assertEqual(len(result['proxy-groups'][1]['proxies']), 1)
                self.assertEqual(result['proxies'][0]['ws-opts']['path'], '/ws?ed=2560')
                self.assertEqual(result['rules'], template['rules'])
                self.assertEqual(sorted(status['host_counts'].values()), [1, 1])
                result, status = server.build(self.c, 'CTC')
                self.assertEqual(status['sources'], ['Telecom'])
                self.assertEqual([node['server'] for node in result['proxies']], ['8.8.8.8', 'openai.com'])

    def test_panel_accounts_and_shared_weight(self):
        c = copy.deepcopy(self.c)
        c['hosts'] = [{'name': 'a.example', 'usage_account': 1},
                      {'name': 'b.example', 'usage_account': 1},
                      {'name': 'c.example', 'usage_account': 2}]
        accounts = [{'ID': 1, 'UpdateTime': time.time() * 1000, 'Usage': {'success': True, 'total': 20, 'max': 100}},
                    {'ID': 2, 'UpdateTime': time.time() * 1000, 'Usage': {'success': True, 'total': 20, 'max': 100}}]
        with patch.object(server, 'fetch', return_value=b'{}'), patch.object(server, 'panel_accounts', return_value=accounts):
            weights, dynamic = server.host_weights(c)
            self.assertTrue(dynamic)
            self.assertAlmostEqual(weights[0][1] + weights[1][1], weights[2][1])
            accounts[0]['Usage']['total'] = 120
            weights, dynamic = server.host_weights(c)
            self.assertEqual(weights[0][1], 0)
            self.assertEqual(weights[1][1], 0)
            accounts[1]['Usage']['total'] = 120
            with self.assertRaises(ValueError):
                server.host_weights(c)

    def test_no_mapping_does_not_claim_dynamic(self):
        accounts = [{'ID': 1, 'UpdateTime': time.time() * 1000, 'Usage': {'success': True, 'total': 80, 'max': 100}}]
        with patch.object(server, 'fetch', return_value=b'{}'), patch.object(server, 'panel_accounts', return_value=accounts):
            weights, dynamic = server.host_weights(self.c)
            self.assertFalse(dynamic)
            self.assertEqual([w for _, w in weights], [1, 1])

    def test_ini_remote_order_duplicate_groups_and_empty_chain(self):
        ini = '[custom]\nruleset=Direct,[]DOMAIN,local.test\nruleset=Proxy,https://rules.example/list\nruleset=Proxy,[]FINAL\ncustom_proxy_group=Proxy`select`[]JP Pool`.*\ncustom_proxy_group=Direct`select`[]DIRECT\ncustom_proxy_group=JP Pool`url-test`JP \\[`https://test.example`300,,50\ncustom_proxy_group=Chain`url-test`JP ↪ \\[`https://test.example`300\ncustom_proxy_group=Direct`select`[]DIRECT`[]Proxy\n'
        routing = server.compile_ini(ini, lambda url: '# comment\nIP-CIDR,1.1.1.0/24,no-resolve\n')
        self.assertEqual(routing['rules'], ['DOMAIN,local.test,Direct', 'IP-CIDR,1.1.1.0/24,Proxy,no-resolve', 'MATCH,Proxy'])
        groups, empty = server.make_groups(routing['definitions'], [{'name': 'JP [test]'}])
        self.assertEqual(len([g for g in groups if g['name'] == 'Direct']), 1)
        self.assertEqual(next(g for g in groups if g['name'] == 'Direct')['proxies'], ['DIRECT'])
        self.assertEqual(next(g for g in groups if g['name'] == 'JP Pool')['proxies'], ['JP [test]'])
        self.assertEqual(next(g for g in groups if g['name'] == 'Chain')['proxies'], ['REJECT'])
        self.assertEqual(empty, ['Chain'])

    def test_cf_verify_manual_group_in_both_profiles(self):
        settings = dict(rule_template_url='https://rules.example/verify', rule_cache_seconds=300)
        ini = """[custom]
ruleset=CF Verify,[]DOMAIN,challenges.cloudflare.com
ruleset=CodeAgent,[]DOMAIN-SUFFIX,chatgpt.com
ruleset=Proxy,[]FINAL
custom_proxy_group=Proxy`select`.*
custom_proxy_group=CodeAgent`select`.*
custom_proxy_group=CF Verify`select`[]CodeAgent`[]Proxy`[]DIRECT"""
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)), patch.object(server, 'fetch', return_value=ini.encode()):
            for build in (server.custom_routing, server.remote_routing):
                groups, rules, _ = build(settings, [dict(name='test')])
                verify, = [g for g in groups if g['name'] == 'CF Verify']
                self.assertEqual(verify['type'], 'select')
                self.assertEqual(verify['proxies'], ['CodeAgent', 'Proxy', 'DIRECT'])
                self.assertEqual(rules[:2], ['DOMAIN,challenges.cloudflare.com,CF Verify', 'DOMAIN-SUFFIX,chatgpt.com,CodeAgent'])

    def test_custom_only_excludes_social_and_game_policies(self):
        settings = {'rule_template_url': 'https://rules.example/a', 'rule_cache_seconds': 300}
        ini = """[custom]
ruleset=Steam,[]DOMAIN-SUFFIX,chat.steamcontent.com
ruleset=Twitter,[]DOMAIN-SUFFIX,x.com
ruleset=Discord,[]IP-CIDR,192.0.2.0/24,no-resolve
ruleset=Proxy,[]DOMAIN,steam.example
ruleset=Proxy,[]FINAL
custom_proxy_group=Proxy`select`[]Twitter`[]Steam`[]Discord`.*
custom_proxy_group=Twitter`select`[]DIRECT
custom_proxy_group=Steam`select`[]DIRECT
custom_proxy_group=Discord`select`[]DIRECT"""
        nodes = [{'name': 'test'}]
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)), \
                patch.object(server, 'fetch', return_value=ini.encode()):
            for _ in range(2):
                groups, rules, _ = server.custom_routing(settings, nodes)
                self.assertEqual([group['name'] for group in groups], ['Proxy'])
                self.assertEqual(rules, ['DOMAIN,steam.example,Proxy', 'MATCH,Proxy'])
            groups, rules, _ = server.remote_routing(settings, nodes)
            self.assertEqual([group['name'] for group in groups], ['Proxy', 'Twitter', 'Steam', 'Discord'])
            self.assertEqual(len(rules), 5)

    def test_last_good_remote_rules_and_url_isolation(self):
        c = {'rule_template_url': 'https://rules.example/a'}
        ini = '[custom]\nruleset=Proxy,[]FINAL\ncustom_proxy_group=Proxy`select`.*'
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            with patch.object(server, 'fetch', return_value=ini.encode()):
                _, rules, status = server.remote_routing(c, [{'name': 'JP [test]'}])
                self.assertFalse(status['rules_stale'])
            with patch.object(server, 'fetch', side_effect=OSError()):
                _, fallback, status = server.remote_routing(c, [{'name': 'HK [test]'}])
                self.assertEqual(rules, fallback)
                self.assertTrue(status['rules_stale'])
                with self.assertRaises(OSError):
                    server.remote_routing({'rule_template_url': 'https://rules.example/b'}, [])

    def test_group_counts_nested_and_invalid_cycle_keeps_snapshot(self):
        nodes = [{'name': 'JP [test]'}]
        groups = [{'name': 'A', 'proxies': ['B', 'JP [test]']}, {'name': 'B', 'proxies': ['JP [test]']}]
        self.assertEqual(server.group_counts(groups, nodes), {'A': 1, 'B': 1})
        c = {'rule_template_url': 'https://rules.example/a'}
        good = '[custom]\nruleset=A,[]FINAL\ncustom_proxy_group=A`select`.*'
        bad = '[custom]\nruleset=A,[]FINAL\ncustom_proxy_group=A`select`[]B\ncustom_proxy_group=B`select`[]A'
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            with patch.object(server, 'fetch', return_value=good.encode()):
                server.remote_routing(c, nodes)
            with patch.object(server, 'fetch', return_value=bad.encode()):
                _, _, status = server.remote_routing(c, nodes)
                self.assertTrue(status['rules_stale'])
            with patch.object(server, 'fetch', side_effect=OSError()):
                groups, _, _ = server.remote_routing(c, nodes)
                self.assertEqual(groups[0]['proxies'], ['JP [test]'])

    def test_visual_form_preserves_private_credentials(self):
        c = copy.deepcopy(self.c)
        c['usage_panel'] = {'url': 'https://panel.example', 'admin_cookie': 'secret'}
        fields = {k: [v] for k, v in {'node_uri': c['node_uri'], 'usage_url': c['usage_url'], 'rule_template_url': 'https://rules.example/a', 'rule_cache_seconds': '300', 'disable_gap': '0.35', 'usage_panel_url': 'https://panel.example', 'host_count': '1', 'source_count': '1', 'host_name_0': 'a.example', 'host_account_0': '3', 'host_enabled_0': 'on', 'source_name_0': 'Mobile', 'source_url_0': 'https://mobile.example', 'source_default_0': 'on'}.items()}
        result = server.form_config(c, fields)
        self.assertEqual(result['usage_panel']['admin_cookie'], 'secret')
        self.assertEqual(result['hosts'][0]['usage_account'], 3)
        self.assertTrue(result['sources'][0]['default'])
        self.assertIn('Host 多选', server.admin_page(result))
        self.assertIn('width=device-width', server.admin_page(result))

    def test_classic_groups_and_subscription_filename(self):
        rules = ['DOMAIN-SUFFIX,openai.com,OpenAI', 'MATCH,Others']
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            (Path(directory) / 'classic-routing.json').write_text(json.dumps({'rules': rules}), encoding='utf-8')
            nodes = [{'name': '🇹🇼 TW [test]'}, {'name': '🇯🇵 JP [test]'}]
            groups, actual, status = server.classic_routing(nodes)
            self.assertEqual([g['name'] for g in groups], [g[0] for g in server.CLASSIC_GROUPS])
            self.assertEqual(actual, rules)
            self.assertEqual(next(g for g in groups if g['name'] == 'TWMedia')['proxies'], ['🇹🇼 TW [test]', 'Proxy'])
            self.assertEqual(status['pool_counts']['OpenAI'], 2)
        c = {'subscription_filenames': {'ctc': '成都电信_yuanclash.yaml'}}
        self.assertEqual(server.subscription_filename(c, 'CTC'), '成都电信_yuanclash.yaml')
        with self.assertRaises(ValueError):
            server.subscription_filename({'subscription_filenames': {'ctc': '../bad.yaml'}}, 'CTC')

    def test_subscription_links_pin_selected_style(self):
        c = {'public_base_url': 'https://sub.example', 'subscription_token': 'secret', 'output_style': 'pools'}
        self.assertTrue(server.subscription_links(c)['电信订阅'].endswith('/CTC/pools'))

    def test_subscription_userinfo_maps_requests_to_kib(self):
        c = {'hosts': [{'usage_account': 1}, {'usage_account': 2}],
             'request_quota_display': {'total_requests': 700000, 'requests_per_kib': 1000, 'expire': 4102329600}}
        accounts = [
            {'ID': 1, 'Usage': {'success': True, 'total': 2500, 'max': 100000}},
            {'ID': 2, 'Usage': {'success': True, 'total': 5000, 'max': 100000}},
            {'ID': 99, 'Usage': {'success': True, 'total': 90000, 'max': 100000}},
        ]
        with patch.object(server, 'panel_accounts', return_value=accounts):
            self.assertEqual(server.subscription_userinfo(c),
                             'upload=7680; download=0; total=204800; expire=4102329600')
        with patch.object(server, 'panel_accounts', side_effect=OSError()):
            self.assertEqual(server.subscription_userinfo(c),
                             'upload=0; download=0; total=716800; expire=4102329600')

    def test_custom_endpoint_selection_fast_then_latency_fallback(self):
        header = 'IP地址,端口,城市,TLS,平均延迟,下载速度(MB/s)\n'
        rows = ['1.1.1.1,443,JP,true,30,11', '1.1.1.1,443,JP,true,22,11',
                'bad,443,JP,true,1,100', '127.0.0.1,443,KR,true,1,200',
                '1.0.0.1,8443,HK,true,10,12', '8.8.8.8,2053,KR,true,5,9']
        settings = {'sources': [{'name': 'test', 'url': 'https://csv.example/a'}],
                    'speed_threshold': 10}
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)), patch.object(server, 'fetch', return_value=(header + '\n'.join(rows)).encode()):
            selected, failed = server.custom_candidates(settings)
        self.assertEqual(failed, [])
        self.assertEqual([x['latency'] for x in selected], [10, 22, 5])

    def test_probe_prefers_stable_success_and_limits_count(self):
        rows = [dict(speed=20, port=i) for i in range(14)]
        times = [[0,0], [10,0], [30,400], [160,160]] + [[500,500]] * 10
        ranked = server.rank_samples(rows, times)
        self.assertEqual(len(ranked), 10)
        self.assertEqual([r['port'] for r in ranked[:2]], [3,2])
        self.assertTrue(all(r['misses'] == 0 for r in ranked))

    def test_independent_rankings_and_failed_refresh(self):
        a, b = dict(name='a'), dict(name='b')
        settings = dict(sources=[], speed_threshold=10, nodes=[a, b])
        rows = [dict(server='1.1.1.1', port=i) for i in range(10)]
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)), patch.object(
                server, 'custom_candidates', return_value=(rows, [])), patch.object(
                server, 'measure_entries', side_effect=[rows, rows[::-1], [], rows]) as probe, patch.object(server, 'public_custom_candidates', return_value=([], [])):
            self.assertTrue(server.refresh_rankings(settings))
            first = server.read_rankings()
            key_a, key_b = (server.ranking_key(settings, n) for n in (a, b))
            self.assertEqual(first[key_a]['entries'][0]['port'], 0)
            self.assertEqual(first[key_b]['entries'][0]['port'], 9)
            self.assertFalse(server.refresh_rankings(settings))
            latest = server.read_rankings()
            self.assertEqual(latest[key_a], first[key_a])
            self.assertEqual(latest[key_b]['entries'][0]['port'], 0)
            self.assertEqual(probe.call_count, 4)

    def test_probe_control_is_separate_from_config_save(self):
        c = dict(subscription_token='test', admin_password='test', sources=[])
        with patch.dict(server.os.environ, {'CFOPT_PROBE_BIN': '/test'}):
            page = server.custom_admin_page(c)
        self.assertEqual(page.count('<form '), 2)
        self.assertEqual(page.count('name="csrf_token"'), 2)
        self.assertIn('value="probe"', page)
        self.assertIn('value="custom"', page)

    def test_peak_selection_keeps_unique_stable_entries_and_regular_ips(self):
        ranked = [dict(server=f'192.0.2.{i}', port=443, peak=True, misses=0) for i in range(1, 11)]
        ranked.insert(0, dict(server='192.0.2.20', port=443, peak=True, misses=1))
        ranked.insert(2, dict(server='192.0.2.1', port=8443, peak=True, misses=0))
        ranked.extend(dict(server=f'198.51.100.{i}', port=443, peak=False) for i in range(1, 8))
        chosen = server.select_custom_ips(ranked)
        self.assertEqual(len(chosen), 10)
        self.assertEqual(len({r['server'] for r in chosen}), 10)
        self.assertEqual(sum(r['peak'] for r in chosen), 5)
        self.assertTrue(all(not r.get('misses') for r in chosen))
        faster = server.select_custom_ips(ranked[-7:] + ranked[:-7])
        self.assertEqual(sum(r['peak'] for r in faster), 3)
        self.assertEqual(len(faster), 10)

    def test_filter_slow_entries_keeps_regions_and_numbering(self):
        speeds = [('a','JP',v) for v in [0,1,3,2,0.2]] + [('b','JP',0), ('a','HK',0)]
        self.assertEqual(server.filter_slow_entries(list(range(7)), speeds, 1), [1,2,3,4])
        speeds = [('a','JP',v/10) for v in range(11)] + [('b','JP',0.1)] + [('a','US',2)]*12
        self.assertEqual(server.filter_slow_entries(list(range(24)), speeds, 1), list(range(3,24)))

    def test_quality_ties_and_peak(self):
        rows = [{'下载速度(MB/s)': .5, '平均延迟': i, '丢包率': int(i == 0)} for i in range(11)]
        stats = []
        chosen = server.filter_slow_entries(list(range(11)), [('a','JP',.5)]*10 + [('a','Peak',.5)], 1, rows, stats)
        self.assertEqual(chosen, list(range(1,9))+[10])
        self.assertEqual(stats[0]['dropped'], 2)

    def test_weighted_final_hosts(self):
        self.c['hosts'][0]['weight'] = 2
        with patch.object(server, 'usage_json', return_value={}):
            weights, dynamic = server.host_weights(self.c)
        self.assertFalse(dynamic)
        nodes = [{'ws-opts': {'headers': {}}} for _ in range(30)]
        server.assign_hosts(nodes, weights)
        self.assertEqual(sum(n['servername']=='a.example' for n in nodes), 20)
        self.assertTrue(all(n['servername']==n['ws-opts']['headers']['Host'] for n in nodes))
        self.c['hosts'][0]['weight'] = 100
        data = {'hosts': {'a.example': dict(used=99, limit=100, updated_at=time.time())}}
        with patch.object(server, 'usage_json', return_value=data):
            server.assign_hosts(nodes, server.host_weights(self.c)[0])
        self.assertTrue(all(n['servername']=='b.example' for n in nodes))

    def test_hk_verified_before_limit(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(server,'ROOT',Path(folder)), patch.object(
                server,'fetch',return_value=b'8.8.8.8:443#HK\n1.1.1.1:443#HK'):
            c = dict(proxyip_per_country=1, hk_proxyip_good=['1.1.1.1:443'])
            self.assertEqual(server.proxyip_pool(c)[0]['HK'], c['hk_proxyip_good'])
            c['hk_proxyip_good'] = ['invalid']
            self.assertEqual(server.proxyip_pool(c)[0]['HK'], ['8.8.8.8:443'])

    def test_previous_only_after_two_successes(self):
        source = dict(url='https://a.example')
        header = 'IP地址,端口,TLS,城市,下载速度(MB/s),丢包率\n'
        with tempfile.TemporaryDirectory() as folder, patch.object(server,'ROOT',Path(folder)), patch.dict(
                server.os.environ, CFOPT_PROBE_BIN='test'), patch.object(server.threading,'Thread') as thread:
            path = Path(folder) / ('csv-'+server.hashlib.sha256(source['url'].encode()).hexdigest()+'.previous')
            path.write_text(header+'1.1.1.1,443,true,JP,5,0\n8.8.8.8,443,true,JP,4,0\n',encoding='utf8')
            self.assertEqual(server.previous_entries(source, [], {}, 1), [])
            args = thread.call_args.kwargs['args']
            with patch.object(server,'measure_entries',return_value=[
                    dict(r, misses=i, score=100) for i,r in enumerate(args[2])]):
                server.recheck_previous(*args)
            rows = server.previous_entries(source, [], {}, 1)
            self.assertEqual([r['IP地址'] for r in rows], ['1.1.1.1'])

    def test_csv_cache_is_bounded_and_source_specific(self):
        data = 'IP地址,端口,TLS\n1.1.1.1,443,true\n'.encode()
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)):
            with patch.object(server, 'fetch', return_value=data):
                rows, stale = server.csv_rows('a')
                self.assertFalse(stale)
            with patch.object(server, 'fetch', side_effect=OSError):
                self.assertEqual(server.csv_rows('a'), (rows, True))
                with self.assertRaises(OSError):
                    server.csv_rows('b')
                with patch.object(time, 'time', return_value=time.time() + 7300), self.assertRaises(OSError):
                    server.csv_rows('a')

    def test_channel_names(self):
        self.assertEqual(server.channel_label('edge-jp'), '🇯🇵JP · edge')
        self.assertEqual(server.channel_label('west-Honduras[HN]'), '🇭🇳HN · west')

    def test_explicit_exit_country_and_display_name_preserve_existing_ranking(self):
        old = {'name': 'west-Honduras[HN]', 'uuid': '00000000-0000-4000-8000-000000000000',
               'servername': 'node.example.com', 'path': '/ws', 'enabled': True}
        new = dict(old, display_name='west', exit_country='HN')
        settings = dict(sources=[], speed_threshold=10)
        self.assertEqual(server.channel_label(new), server.channel_label(old))
        self.assertEqual(server.ranking_key(settings, old), server.ranking_key(settings, new))
        self.assertEqual(server.channel_label(dict(new, exit_country='JP')), '🇯🇵JP · west')
        self.assertEqual(server.custom_proxy(dict(new, ws_host='ws.example.com'),
                         {'server': '1.1.1.1', 'port': 443}, 'test')['ws-opts']['headers']['Host'], 'ws.example.com')

    def test_candidate_feed_regions_and_empty_vvhan(self):
        now = int(time.time())
        health = dict(generated=now, timestamps=dict(ips=now, cleanip=now), status={
            'ips': dict(valid=2, refreshed=True),
            'cleanip': dict(valid=1, refreshed=True),
            'vvhan': dict(valid=0, refreshed=False),
        })
        with tempfile.TemporaryDirectory() as folder, patch.object(server, 'ROOT', Path(folder)):
            root = Path(folder)
            self.assertEqual(server.candidate_health(), {})
            (root / 'candidate-health.json').write_text(json.dumps(health))
            (root / 'custom-ip-candidates.json').write_text(json.dumps([
                dict(server='1.1.1.1', port=443, region='SIN'),
                dict(server='8.8.8.8', port=443, region='HKG'),
                dict(server='127.0.0.1', port=443, region='NRT')]))
            self.assertEqual([r['source'] for r in server.local_ip_candidates()], ['CFOpt-SIN','CFOpt-HKG'])
            (root / 'public-custom-cleanip.txt').write_text('1.1.1.1:443\n')
            with patch.object(server, 'fetch') as fetch:
                rows, failed = server.public_custom_candidates()
                fetch.assert_not_called()
            self.assertEqual(failed, ['VVHan'])
            self.assertEqual([r['server'] for r in rows], ['1.1.1.1'])
            self.assertFalse(server.candidate_health()['feeds']['vvhan']['ok'])

    def test_custom_build_uses_stable_names_and_manual_groups(self):
        c = {'rule_template_url': 'https://rules.example/config.ini',
             'custom_subscription': {
                 'filename': '美国自建节点.yaml', 'speed_threshold': 10, 'per_region': 2,
                 'rule_template_url': 'https://rules.example/config.ini', 'rule_cache_seconds': 300,
                 'sources': [{'name': 'test', 'url': 'https://csv.example/a'}],
                 'nodes': [{'name': 'CF-CDN-本地优选', 'uuid': '00000000-0000-4000-8000-000000000000',
                            'servername': 'node.example.com', 'path': '/test-only', 'enabled': True}]}}
        selected = [{'server': f'1.1.1.{i + 1}', 'port': 2087, 'latency': i + 1,
                              'speed': 20, 'source': 'test'} for i in range(10)]
        routing = ([{'name': 'Proxy', 'type': 'select', 'proxies': []},
                    {'name': 'Direct', 'type': 'select', 'proxies': []}],
                   ['DOMAIN-SUFFIX,example.com,Proxy', 'MATCH,Proxy'], False)
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)), \
                patch.object(server, 'custom_candidates', return_value=(selected, [])), \
                patch.object(server, 'custom_routing', return_value=routing):
            (Path(directory) / 'template.json').write_text('{}')
            result, status = server.build_custom(c)
        self.assertEqual(len(result['proxies']), 10)
        self.assertEqual(result['proxies'][0]['name'], 'CF-CDN-本地优选-00')
        self.assertNotIn('1.1.1.1', result['proxies'][0]['name'])
        self.assertEqual(result['proxies'][0]['ws-opts']['headers']['Host'], 'node.example.com')
        self.assertEqual(status['nodes'], 10)
        settings = server.validate_custom_settings(c)
        key = server.ranking_key(settings, settings['nodes'][0])
        domains = [dict(server=f'edge{i}.example.com', port=443, latency=100, speed=1, source='test')
                   for i in range(5)]
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)), \
                patch.object(server, 'custom_candidates', return_value=(selected, [])), \
                patch.object(server, 'custom_routing', return_value=routing):
            (Path(directory) / 'template.json').write_text('{}')
            (Path(directory) / 'custom-domain-rankings.json').write_text(json.dumps({
                key: {'timestamp': time.time(), 'entries': domains}}))
            result, status = server.build_custom(c)
        self.assertEqual(len(result['proxies']), 15)
        self.assertEqual(result['proxies'][10]['name'], 'CF-CDN-本地优选-域名-00')
        self.assertEqual(result['proxies'][14]['server'], 'edge4.example.com')
        self.assertEqual(result['proxies'][14]['ws-opts']['headers']['Host'], 'node.example.com')


class UsageCacheTests(unittest.TestCase):
    def test_form_token_handles_null_origin_and_rejects_forgery(self):
        c = {'admin_password': 'test-password', 'subscription_token': 'test-token'}
        token = server.admin_form_token(c)
        self.assertTrue(server.allowed_admin_write(c, {'csrf_token': [token]}, 'null', '192.168.0.122:19090'))
        self.assertFalse(server.allowed_admin_write(c, {}, 'null', '192.168.0.122:19090'))
        self.assertFalse(server.allowed_admin_write(c, {'csrf_token': ['forged']}, 'http://192.168.0.122:19090', '192.168.0.122:19090'))
        page = server.protect_admin_forms('<form method="post"></form><form></form>', c)
        self.assertEqual(page.count('name="csrf_token"'), 2)

    def setUp(self):
        server.USAGE_CACHE.clear()
        server.USAGE_RETRY_AFTER.clear()

    def test_hour_cache_and_five_minute_failure_cooldown(self):
        with patch.object(server.time, 'monotonic', return_value=1000) as clock, patch.object(server, 'fetch') as fetch:
            fetch.return_value = b'{"hosts": {}}'
            server.usage_json('https://usage.example/data')
            clock.return_value = 4599
            server.usage_json('https://usage.example/data')
            self.assertEqual(fetch.call_count, 1)
            clock.return_value = 4601
            fetch.side_effect = OSError('offline')
            with self.assertRaises(OSError):
                server.usage_json('https://usage.example/data')
            clock.return_value = 4900
            with self.assertRaises(ValueError):
                server.usage_json('https://usage.example/data')
            self.assertEqual(fetch.call_count, 2)
            clock.return_value = 4901
            fetch.side_effect = None
            server.usage_json('https://usage.example/data')
            self.assertEqual(fetch.call_count, 3)

    def test_concurrent_refresh_is_shared(self):
        from concurrent.futures import ThreadPoolExecutor
        with patch.object(server, 'fetch', return_value=b'{"hosts": {}}') as fetch:
            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(lambda _: server.usage_json('https://usage.example/data'), range(20)))
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(len(results), 20)


if __name__ == '__main__':
    unittest.main()
