# mvvm Connector for Odoo 19.0

Connect Odoo Manufacturing to [mvvm](https://mvvm.cloud), the factory agent, in one click and read-only.

* Install **mvvm_connector** (needs Manufacturing and Inventory), open **mvvm → Connect** and press **Connect mvvm now**.
* It creates the user **mvvm Connector** (no password, read-only) and an API key. It sends them to mvvm from your Odoo server, and you confirm the link in mvvm.
* Every hour mvvm reads:
  * work centres, which become production lines;
  * finished work orders, scrap and time losses, which give plan vs actual, good units and downtime with its main reason;
  * reorder points under their minimum, which raise material alerts.
* It can only read: every write, create or delete is refused by Odoo.

Branches: `17.0`, `18.0`, `19.0`, `20.0` (one per Odoo version). Licence: LGPL-3. Support: mzamkah@mvvm.cloud
