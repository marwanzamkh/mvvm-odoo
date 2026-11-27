{
    "name": "mvvm Connector — the factory agent for your production",
    "summary": "Connect Odoo Manufacturing to mvvm: a read-only access group and a one-click connection (user and API key made for you). mvvm reads work centres, work orders, scrap, time losses and reorder points to show plan vs actual, downtime and decisions, and lets you test changes in its simulation lab before you adopt them.",
    "version": "19.0.1.0.0",
    "category": "Manufacturing",
    "author": "1st Mall (mvvm)",
    "website": "https://mvvm.cloud",
    "license": "LGPL-3",
    "depends": ["mrp", "stock"],
    "external_dependencies": {"python": ["requests"]},
    "data": [
        "security/mvvm_security.xml",
        "security/ir.model.access.csv",
        "views/mvvm_menu.xml",
    ],
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": True,
}
