# Official authority source discovery catalog

## Purpose and status

This catalog maps official agency portals and documented interfaces to the authority registry and source-rights register. It is a **discovery inventory, not endpoint validation**. It contains 20 sources across federal, state, regional, county, and municipal authorities.

- `config/authority-source-catalog.json` records source discovery metadata, access model, data classes, endpoint maturity, and the corresponding rights-register ID.
- `schemas/authority-source-catalog.schema.json` defines the catalog contract.
- `scripts/validate_authority_source_catalog.py` checks source/authority/rights references and fail-closed flags.
- `config/source-rights.json` now contains 31 entries. All 20 new portal entries are `BLOCKED_PENDING_REVIEW`; operation permissions remain unknown (`null`).
- Unknown CAPTCHA/authentication/block status is represented as `null`, not guessed as false.

## Sources discovered

### Federal

- USACE Jacksonville District regulatory public notices: public notice page; no bulk permit API established.
- EPA ECHO web services: query-only REST-like services; EPA directs large-volume users to its official data downloads.
- USFWS IPaC Location API and ECOSphere data services: documented REST interfaces; IPaC warns that API-key requirements may change. No API calls are authorized.
- NOAA Fisheries EFH Mapper and Southeast externally published dataset catalog: GIS discovery/download resources; assess each dataset separately.
- FEMA National Flood Hazard Layer MapServer: public effective flood-hazard service; preserve effective vintage and panel identity.

### State

- FDEP ERP/State 404 permit discovery, GIS/Open Data discovery, and NPDES permit lists.
- FWC Geospatial Open Data Portal.
- FDACS Geospatial Open Data Portal.
- Florida DOH wastewater GIS layer, including septic-related context; parcel association, semantics, privacy, and rights remain unresolved.

### Regional

- NWFWMD GIS Data Directory.
- SRWMD GIS data and Document Center bulk downloads.
- SJRWMD GIS/Open Data guidance.
- SWFWMD Geospatial Open Data Portal, including a documented Regulatory ZIP download application.
- SFWMD GIS and Geospatial Open Data Portal.

### Local proving ground

- Volusia County Connect Live: official public research for permits, projects, cases, violations, and contractors; registered functions include applications and inspections.
- New Smyrna Beach EnerGov: official page distinguishes public Permit Inquiry/Parcel Inquiry from registered contractor application workflows.

## Material limitations and access rules

- Portal discovery does not prove that every linked dataset is machine-readable or complete.
- No authenticated contractor or applicant workflows are automated. No fake accounts, CAPTCHA bypass, session scraping, unlinked-ID enumeration, or access-control circumvention.
- API documentation is not a license. Every source has a separate rights-register entry; collection, storage, transformation, display, and redistribution remain blocked pending review.
- For EPA large-volume data, prefer EPA's official bulk download path over repeated API queries.
- SJRWMD says its common CUP and WWCR layers are available through its Open Data site, while other GIS data may require separate inquiries; its ERP bulk package is not confirmed.
- FDEP's shared Water Permitting Portal covers records back to 2007 and excludes exempt projects; do not claim complete historical ERP coverage from that portal alone.
- New Smyrna Beach's public permit inquiry is distinct from its registered contractor workflow.
- Volusia's public research functions are distinct from registered transactional functions.
- No source endpoint in this catalog has been runtime-tested by this change, and no permit records have been acquired.

## Validation

```bash
python scripts/validate_authority_source_catalog.py
python -m unittest discover -s tests -p 'test_authority_source_catalog.py'
```

The validator confirms that each catalog item resolves to an authority and a source-rights entry, and that collection/publication remain disabled. It does not certify legal permission, data completeness, endpoint availability, or API behavior.

## Official discovery references

- USACE public notices: <https://www.saj.usace.army.mil/Missions/Regulatory/Public-Notices/>
- EPA ECHO web services: <https://echo.epa.gov/tools/web-services>
- USFWS IPaC API: <https://ipac.ecosphere.fws.gov/location/api>
- USFWS ECOSphere services: <https://ecos.fws.gov/ecp/services>
- NOAA EFH Mapper: <https://www.fisheries.noaa.gov/resource/map/essential-fish-habitat-mapper>
- FEMA NFHL service: <https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer>
- FDEP permit discovery: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/finding-erp-permit-dep-internet>
- FDEP GIS: <https://floridadep.gov/otis/enterprise-application-services/gis>
- FWC data: <https://geodata.myfwc.com/>
- FDACS data: <https://geodata.fdacs.gov/>
- NWFWMD GIS: <https://nwfwater.com/data-publications/gis-mapping/gis-data-directory/>
- SRWMD GIS: <https://www.mysuwanneeriver.com/154/GIS-Data>
- SJRWMD GIS: <https://ra.sjrwmd.com/data/gis/>
- SWFWMD data: <https://data-swfwmd.opendata.arcgis.com/>
- SFWMD GIS: <https://www.sfwmd.gov/science-data/gis>
- Volusia permit center: <https://www.volusia.org/services/growth-and-resource-management/building-and-zoning/permit-and-zoning-center/>
- New Smyrna Beach online permits: <https://www.cityofnsb.com/598/Online-Permitting>
