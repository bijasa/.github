#!/usr/bin/env python3
"""Write profile/README.md. Images use absolute raw URLs so they render on the org page."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://raw.githubusercontent.com/bijasa/.github/main/profile/assets"


def pic(name, alt, width="100%", href=None):
    tag = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{BASE}/{name}-dark.svg">'
           f'<source media="(prefers-color-scheme: light)" srcset="{BASE}/{name}-light.svg">'
           f'<img alt="{alt}" src="{BASE}/{name}-light.svg" width="{width}"></picture>')
    return f'<a href="{href}">{tag}</a>' if href else tag


def btn(name, alt, href):
    return (f'<a href="{href}"><picture><source media="(prefers-color-scheme: dark)" srcset="{BASE}/btn-{name}-dark.svg">'
            f'<img alt="{alt}" src="{BASE}/btn-{name}-light.svg" height="44"></picture></a>')


S = "https://bijasa.com"

README = f"""<div align="center">

{pic("hero", "Bijasa. Deep roots. Long reach. Custom software, built from the roots up.", href=S)}

<sub>Bijasa comes from <i>bija</i>, the seed. We are a software engineering company in Pune, India. We design and build software of every kind, from idea to launch.</sub>

<br>

{btn("site", "bijasa.com", S)}&nbsp;
{btn("email", "hello@bijasa.com", "mailto:hello@bijasa.com")}&nbsp;
{btn("linkedin", "Bijasa on LinkedIn", "https://www.linkedin.com/company/bijasa/")}&nbsp;
{btn("internships", "Internships at Bijasa", S + "/careers/internships/")}

</div>

<br>

{pic("section-philosophy", "01 · Six beliefs, every project")}

{pic("beliefs", "Six beliefs: understand the work before the code; decide the hard things early; show working software, not slides; use proven tools, and new ones when they earn it; build it so others can run it; stay for what comes after launch.", href=S + "/blog/how-we-build/")}

<br>

{pic("section-services", "02 · What we build")}

<div align="center">

{pic("service-web", "Web, desktop and mobile: apps people rely on", "32%", S + "/services/web-mobile-development/")}
{pic("service-cloud", "Cloud and DevOps: platforms that stay up", "32%", S + "/services/cloud-platforms-devops/")}
{pic("service-data", "Data engineering and AI: data you can trust", "32%", S + "/services/data-engineering-ai/")}

</div>

<details>
<summary><b>Sectors we work across</b> &nbsp;<sub>every sector has its own rules; the discipline underneath stays the same</sub></summary>
<br>

| Sector | What it takes |
|:--|:--|
| **Fintech and payments** | Ledgers that reconcile, audit trails a reviewer can follow, onboarding that is careful without being slow. |
| **Healthcare** | Privacy by default, records that stay correct, interfaces with no room for a wrong click. |
| **Logistics and supply chain** | Live status across many moving parts, tools that work on the road and on a weak network. |
| **Climate and energy** | Data from meters, sensors and suppliers, cleaned and traced, and reporting that stands up to scrutiny. |
| **Commerce and retail** | Catalogue, orders, payments and stock that stay in step, even on the busiest day of the year. |
| **Education** | Learning software that is accessible, works for large audiences and shows progress honestly. |

Not on this list? The approach travels. [Tell us about your sector](mailto:hello@bijasa.com).

</details>

<br>

{pic("section-process", "03 · How we work")}

```mermaid
%%{{init: {{"theme":"base","themeVariables":{{"fontFamily":"ui-sans-serif, system-ui, sans-serif","fontSize":"15px","primaryColor":"#18130e","primaryTextColor":"#f4f0e7","primaryBorderColor":"#c3773e","lineColor":"#c3773e","secondaryColor":"#f1dcc8","tertiaryColor":"#f4f0e7","edgeLabelBackground":"#f4f0e7"}}}}}}%%
flowchart LR
    U(["<b>01 · Understand</b><br/>how the work runs today,<br/>who is involved, what good looks like"])
    S(["<b>02 · Shape</b><br/>what to build first, how it is measured,<br/>scope and cost agreed up front"])
    B(["<b>03 · Build</b><br/>short cycles, working software<br/>at the end of each"])
    G(["<b>04 · Grow</b><br/>launch, handover and support;<br/>we stay to measure and improve"])
    U --> S --> B --> G
    B -. "test on real cases" .-> B
    G -. "plan what comes next" .-> S
    classDef ring fill:#18130e,stroke:#c3773e,stroke-width:2px,color:#f4f0e7
    class U,S,B,G ring
```

> [!TIP]
> **Three ways to work with us.** A short discovery project, a fixed build, or ongoing development and support. Scope and cost are agreed before any work starts, and you see real screens on real data within the first weeks.

<details>
<summary><b>Seven questions to ask any software team before you hire them</b> &nbsp;<sub>including us</sub></summary>
<br>

1. **Who will you talk to before you design anything?** If the answer is only the person paying, the software will match the brief and miss the work.
2. **What will you decide in the first two weeks?** Listen for the data model, roles and permissions, integrations and failure cases. If you only hear "screens", be careful.
3. **When will I see working software on real data?** Weeks, not months. A clickable mock-up is useful, but it is not the same thing.
4. **Where will you use AI, and where will you not?** A good team can say both. "Everywhere" is not an answer.
5. **Who will own the code, and what will I get at handover?** Clear, written terms on who owns the source, plus the decisions and documentation another team would need to take over.
6. **What happens in the month after launch?** Someone should be watching how the software is used and fixing what gets in the way.
7. **Can I see something you built and still run?** The best evidence of how a team builds is software it has to live with itself.

<sub>From <a href="{S}/blog/how-we-build/">Most software fails before the first line of code</a> on our blog.</sub>

</details>

<br>

{pic("section-products", "04 · Our own products")}

<div align="center">

{pic("product-bijadex", "Bijadex: desktop billing and stock for retail counters", "49%", S + "/download/bijadex/")}
{pic("product-gearshift", "GearShift: workshop software for service garages", "49%", S + "/work/gearshift/")}
{pic("product-invoicing", "Bijasa Invoicing: free invoices and business documents, no signup", "49%", "https://invoicing.bijasa.com")}
{pic("product-typing", "Bijasa Typing: free typing practice for government exams in English, Hindi and Marathi", "49%", "https://typing.bijasa.com")}

</div>

<details>
<summary><b>Release downloads</b></summary>
<br>

| Product | Platform | Get it |
|:--|:--|:--|
| **Bijadex** | Windows · macOS (Apple silicon and Intel) | [Download page]({S}/download/bijadex/) · [Releases](https://github.com/bijasa/bijadex-releases/releases/latest) |
| **GearShift** | Windows | [Download page]({S}/download/gearshift/) · [Releases](https://github.com/bijasa/gearshift-releases/releases/latest) |
| **Bijasa Invoicing** | Any browser | [invoicing.bijasa.com](https://invoicing.bijasa.com) |
| **Bijasa Typing** | Any browser, works offline | [typing.bijasa.com](https://typing.bijasa.com) |

Case studies for each product are at [bijasa.com/work]({S}/work/).

</details>

<br>

{pic("section-stack", "05 · What we build with")}

{pic("stack", "Tools Bijasa builds with, and the languages across its repositories")}

<br>

{pic("section-contact", "06 · Start a conversation")}

<table>
<tr>
<td width="50%" valign="top">

### Planning something?

A new product, a system that has outgrown its spreadsheet, or an AI idea you want to test. Write to **[hello@bijasa.com](mailto:hello@bijasa.com)** or use the form at **[bijasa.com]({S}/#contact)**.

<kbd>idea</kbd> → <kbd>one conversation</kbd> → <kbd>working software</kbd>

</td>
<td width="50%" valign="top">

### Students

Remote internships in software development and marketing, listed on the AICTE National Internship Portal. The internships are unpaid, and we never charge a fee.

**[See open internships →]({S}/careers/internships/)**

</td>
</tr>
</table>

<details>
<summary><b>Where we are</b> &nbsp;<sub>an interactive map</sub></summary>
<br>

```geojson
{{
  "type": "FeatureCollection",
  "features": [
    {{
      "type": "Feature",
      "properties": {{ "name": "Bijasa", "description": "Pune, Maharashtra: where we work", "marker-color": "#c3773e", "marker-symbol": "star", "marker-size": "large" }},
      "geometry": {{ "type": "Point", "coordinates": [73.8567, 18.5204] }}
    }},
    {{
      "type": "Feature",
      "properties": {{ "name": "Registered office", "description": "Dhule, Maharashtra", "marker-color": "#18130e", "marker-size": "medium" }},
      "geometry": {{ "type": "Point", "coordinates": [74.7749, 20.9042] }}
    }}
  ]
}}
```

We work with clients remotely and in person.

</details>

<br>

{pic("footer", "Deep roots. Long reach.", href=S)}
"""

(ROOT / "profile" / "README.md").write_text(README)
print("wrote profile/README.md")
