# Third-party notices

## ha-lixiang

This project adapts the Li Auto account sign-in, keySuite identity derivation
and x-chj request-signing approach from the open-source project
[C3H3-AI/ha-lixiang](https://github.com/C3H3-AI/ha-lixiang), specifically:

- `custom_components/lixiang_auto/pake_login.py` → `li_energy/pake_login.py`,
  including the separate Livis (理想同学) OAuth client
- `custom_components/lixiang_auto/key_suite.py` → `li_energy/key_suite.py`,
  including the Livis app-level identity key and KID
- the travel / charge request-signing headers from
  `custom_components/lixiang_auto/li_api.py` → `li_energy/li_client.py`
- the browser-assisted new-device SMS verification flow (official H5 URL
  parameters, same-device polling, credential cleanup) from
  `custom_components/lixiang_auto/auth_web.py` / `login_page.html` →
  `li_energy/auth.py`, `li_energy/sms_auth.py` and the SMS modal in
  `li_energy/static/app.js`
- the VSS `vss:get-batch` scope-token exchange and battery SOC signal
  (`Vehicle.Powertrain.Battery.ResidueBattery`) from
  `custom_components/lixiang_auto/li_api.py` → `li_energy/pake_login.py`,
  `li_energy/li_client.py` and `li_energy/vss.py`

The upstream repository is distributed under the following license:

```text
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The RSA private key embedded in `li_energy/key_suite.py` is an app-level
constant published in the upstream reference implementation for deriving a
device signing identity. It is not a user's account credential. This project
does not include any user token, VIN, password or private signing key from a
real account.
