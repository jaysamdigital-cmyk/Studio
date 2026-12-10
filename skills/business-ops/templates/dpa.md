# Data Processing Agreement (template; have a solicitor review before first use)

**Between** {{client.legal_name}} ("Controller") **and** {{agency.legal_name}} ("Processor"), forming part of the services agreement dated {{date}}.

1. **Subject matter and duration.** The Processor processes personal data only to provide the services described in the services agreement ({{services}}), for its term and until data is deleted or returned under clause 9.
2. **Nature and purpose.** Website hosting and maintenance, form handling, analytics configuration, email campaign preparation and reporting, as instructed.
3. **Types of personal data.** {{data_types | default: "Contact details (name, email, phone), enquiry content, technical data (IP address, device/browser)"}}.
4. **Data subjects.** {{subjects | default: "Website visitors, enquirers, customers and newsletter subscribers of the Controller"}}.
5. **Instructions.** The Processor acts only on the Controller's documented instructions (including this agreement and written requests) and tells the Controller if an instruction appears to breach data protection law.
6. **Confidentiality and security.** Staff with access are bound by confidentiality. The Processor keeps appropriate technical and organisational measures: least-privilege access, MFA on all accounts, encryption in transit, secrets kept out of code, and regular updates.
7. **Sub-processors.** The Controller authorises the sub-processors listed in Annex A. The Processor gives at least 14 days' notice of changes, during which the Controller may object, and puts equivalent terms in place with each sub-processor.
8. **Assistance.** The Processor helps the Controller answer data-subject requests, carry out DPIAs and meet security obligations, and reports a personal data breach without undue delay (target: within 24 hours of becoming aware) with the information then available.
9. **End of processing.** At the end of the services, the Processor deletes or returns all personal data at the Controller's choice, unless law requires keeping it.
10. **Audit.** The Processor provides the information needed to show compliance and allows reasonable audits on 30 days' notice.
11. **International transfers.** Only to countries with adequacy regulations, or under the UK IDTA / EU SCCs as applicable.

**Annex A: sub-processors.** Cloudflare, Inc. (hosting, forms, storage) · {{analytics_provider}} · {{email_provider}} · {{other}}

Signed for the Controller: ______________ Date: ______  Signed for the Processor: ______________ Date: ______
