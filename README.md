# E-commerce KPI Dashboard (Python)

Small, dependency-light tool that turns a Shopify-style order export into a one-page HTML report with the KPIs I used to review every week as head of e-commerce and operations at a sportswear brand:

- Gross / net revenue, orders, customers, **average order value (AOV)**
- **Repeat-customer rate** and **monthly cohort retention**
- **Channel / marketplace mix** (online store, marketplaces, B2B wholesale)
- Top products and **return rate**

> ⚠️ Demo project: it ships with a **synthetic data generator** (growth + Black Friday seasonality). No real company data is included.

## Run it
```bash
pip install -r requirements.txt
python ecommerce_kpis.py            # generates sample_orders.csv + report.html
python ecommerce_kpis.py --csv my_orders.csv --out my_report.html
```
Expected CSV columns: `order_id, order_date, customer_id, channel, product, units, unit_price, returned`.

## Stack
Python · pandas · NumPy · matplotlib · HTML report (no server needed)

---
**ES:** Herramienta que convierte una exportación de pedidos tipo Shopify en un informe HTML con los KPIs de e-commerce (facturación, ticket medio, recurrencia, cohortes, mix de canales y marketplaces, devoluciones). Proyecto demo con datos sintéticos.
