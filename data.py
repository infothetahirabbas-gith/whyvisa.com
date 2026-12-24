"""WhyVisa.com catalogue data, from the Worldwide Visa Master Catalogue.

Three independent databases, as the catalogue recommends:
 1. CATEGORIES , 20 purpose categories (A-T) with every listed entry
 2. NAMED_ROUTES, country-specific official route names (Part 7)
 3. FORMATS / PERMITS, visa formats, authorisations, permits & services (Parts 5-6)

IMPORTANT: There is no single official worldwide list of every visa. Entries are
purpose descriptions; some overlap, some are permits/routes, and many exist only
in particular countries. Never present an entry as available in a country unless
NAMED_ROUTES (or a verified official source) supports it.
"""

# (letter, slug, name, icon, blurb, [entries])
CATEGORIES = [
 ("A","travel-visitor","Travel & Visitor","","Tourism, holidays and visiting family or friends.",[
  "Tourist Visa","General Visitor Visa","Holiday Visa","Vacation Visa","Family Visit Visa",
  "Friends Visit Visa","Private Visit Visa","Group Tourist Visa","Individual Tourist Visa",
  "Short-Stay Visitor Visa","Long-Stay Visitor Visa","Multiple-Entry Visitor Visa",
  "Cultural Visitor Visa","Adventure Tourism Visa","Eco-Tourism Visa","Cruise Visitor Visa",
  "Medical Tourism Visitor Visa","Sports Visitor Visa","Leisure Travel Visa","Sightseeing Visa"]),
 ("B","business-commercial","Business & Commercial","","Meetings, conferences, trade and commercial visits.",[
  "Business Visa","Business Visitor Visa","Business Meeting Visa","Business Conference Visa",
  "Exhibition Visa","Trade Fair Visa","Trade Mission Visa","Commercial Visit Visa",
  "Corporate Visitor Visa","Business Negotiation Visa","Contract Signing Visit","Market Research Visit",
  "Supplier Meeting Visit","Client Meeting Visit","Business Training Visa","Professional Networking Visit",
  "Business Delegation Visa","Business Event Visa","Treaty Trader Visa","Treaty Investor Visa"]),
 ("C","religious-pilgrimage","Religious & Pilgrimage","","Umrah, Hajj and other religious travel and work.",[
  "Umrah Visa","Hajj Visa","Religious Pilgrimage Visa","Missionary Visa","Religious Worker Visa",
  "Clergy Visa","Religious Studies Visa","Religious Mission Visa","Religious Conference Visa",
  "Religious Event Visa"]),
 ("D","employment-work","Employment & Work","","Jobs, skilled work, seasonal work and employer sponsorship.",[
  "General Work Visa","Skilled Worker Visa","Highly Skilled Worker Visa","Unskilled Worker Visa",
  "Semi-Skilled Worker Visa","Temporary Work Visa","Permanent Employment Route","Seasonal Worker Visa",
  "Employer-Sponsored Work Visa","Contract Worker Visa","Agricultural Worker Visa","Farm Worker Visa",
  "Construction Worker Visa","Factory Worker Visa","Warehouse Worker Visa","Hospitality Worker Visa",
  "Hotel Worker Visa","Restaurant Worker Visa","Healthcare Worker Visa","Nursing Visa","Doctor Visa",
  "Caregiver Visa","Domestic Worker Visa","Housekeeper Visa","Cleaner Work Visa","Driver Work Visa",
  "Truck Driver Visa","Delivery Worker Visa","Engineer Work Visa","IT Professional Visa",
  "Technician Visa","Manufacturing Worker Visa","Mining Worker Visa","Fishing Worker Visa",
  "Forestry Worker Visa","Seafarer Work Visa","Maritime Worker Visa","Aviation Worker Visa",
  "Airline Crew Visa","Intra-Company Transfer Visa","Graduate Work Visa","Post-Study Work Visa",
  "Working Holiday Visa","Temporary Specialist Worker Visa","International Service Provider Route"]),
 ("E","freelance-remote-work","Freelance & Remote Work","","Digital nomads, freelancers and location-independent work.",[
  "Freelancer Visa","Self-Employment Visa","Digital Nomad Visa","Remote Worker Visa",
  "Remote Employment Visa","Independent Contractor Visa","Online Business Owner Visa",
  "Remote Entrepreneur Visa","Location-Independent Worker Visa","Self-Employed Professional Visa"]),
 ("F","student-education","Student & Education","","School, university, research and exchange study.",[
  "Student Visa","International Student Visa","University Student Visa","College Student Visa",
  "School Student Visa","Primary Education Visa","Secondary Education Visa","Undergraduate Student Visa",
  "Postgraduate Student Visa","Master's Student Visa","PhD Student Visa","Research Student Visa",
  "Exchange Student Visa","Study Abroad Visa","Scholarship Student Visa","Vocational Training Visa",
  "Technical Education Visa","Language Course Visa","Short-Term Study Visa","Long-Term Study Visa",
  "Internship Visa","Academic Visitor Visa","Research Scholar Visa","Student Dependant Visa",
  "Student Guardian Visa","Graduate Trainee Visa","Teaching Assistant Visa"]),
 ("G","family-relationship","Family & Relationship","‍‍","Spouses, partners, children, parents and family reunion.",[
  "Spouse Visa","Marriage Visa","Fiancé Visa","Fiancée Visa","Partner Visa","Civil Partner Visa",
  "Family Reunion Visa","Family Reunification Visa","Family Visit Visa","Family Settlement Visa",
  "Dependant Visa","Dependant Child Visa","Parent Visa","Adult Dependant Relative Visa","Child Visa",
  "Adopted Child Visa","Family Sponsorship Route","Sponsored Relative Visa","Parent Reunion Visa",
  "Family Migration Route"]),
 ("H","medical","Medical","","Treatment, surgery and medical travel with attendants.",[
  "Medical Visa","Medical Treatment Visa","Medical Tourism Visa","Hospital Treatment Visa",
  "Surgery Visa","Emergency Medical Visa","Specialist Treatment Visa","Dental Treatment Visa",
  "Rehabilitation Treatment Visa","Organ Transplant Treatment Visa","Medical Attendant Visa",
  "Patient Companion Visa","Medical Consultation Visa"]),
 ("I","transit","Transit","","Passing through a country en route to somewhere else.",[
  "Transit Visa","Airport Transit Visa","Airside Transit Visa","Landside Transit Visa",
  "Seaport Transit Visa","Maritime Transit Visa","Crew Transit Visa","Airport Stopover Visa",
  "Short-Term Transit Visa","Multiple-Transit Visa"]),
 ("J","investment-entrepreneurship","Investment & Entrepreneurship","","Investors, founders, startups and business owners.",[
  "Investor Visa","Business Investor Visa","Entrepreneur Visa","Startup Visa","Startup Founder Visa",
  "Business Owner Visa","Company Founder Visa","Company Director Visa","Business Establishment Route",
  "Business Expansion Route","Corporate Investor Visa","Capital Investment Visa",
  "Real Estate Investor Visa","Investment Migration Route","Golden Visa","High-Net-Worth Investor Visa",
  "Venture Capital Investor Visa","Innovation Founder Visa","Business Acquisition Route",
  "Franchise Investor Visa"]),
 ("K","permanent-residence-settlement","Permanent Residence & Settlement","","Long-term residence, settlement and skilled migration.",[
  "Permanent Residency","Permanent Residence Permit","Skilled Migration","Express Entry",
  "Employment-Based Immigration","Family-Based Immigration","Investor Immigration",
  "Entrepreneur Immigration","Provincial Nominee Programme","State Nomination Route",
  "Regional Migration","Long-Term Residence","Settlement Visa","Indefinite Leave to Remain",
  "Returning Resident Visa","Retirement Residence","Points-Based Immigration",
  "Exceptional Talent Immigration","Independent Migration","Long Residence Settlement"]),
 ("L","diplomatic-government","Diplomatic & Government","","Diplomats, officials and government delegations.",[
  "Diplomatic Visa","Official Visa","Government Official Visa","Government Delegation Visa",
  "Diplomatic Mission Visa","Embassy Staff Visa","Consular Officer Visa",
  "International Organisation Visa","Military Personnel Visa","NATO Personnel Visa",
  "Official Government Business Visa","International Conference Delegate Visa"]),
 ("M","media-arts-entertainment","Media, Arts & Entertainment","","Journalists, artists, performers and athletes.",[
  "Journalist Visa","Media Visa","Reporter Visa","Photographer Visa","Film Production Visa",
  "Television Production Visa","Documentary Filmmaker Visa","Artist Visa","Performing Artist Visa",
  "Musician Visa","Entertainer Visa","Actor Visa","Performer Visa","Professional Athlete Visa",
  "Amateur Athlete Visa","Sports Competition Visa","Coach Visa","Sports Official Visa",
  "Cultural Exchange Visa","Creative Professional Visa"]),
 ("N","research-academic","Research & Academic","","Researchers, scientists, professors and scholars.",[
  "Researcher Visa","Scientist Visa","Academic Visa","Professor Visa","Visiting Professor Visa",
  "Scholar Visa","Research Fellow Visa","Laboratory Research Visa","Scientific Exchange Visa",
  "Academic Exchange Visa","University Research Visa","Technical Research Visa","Visiting Academic Visa"]),
 ("O","training-exchange","Training & Exchange","","Training, apprenticeships, youth and professional exchange.",[
  "Industrial Training Visa","Professional Training Visa","Corporate Training Visa",
  "Exchange Visitor Visa","Youth Exchange Visa","Apprenticeship Visa","Skill Development Visa",
  "Professional Exchange Visa","Educational Exchange Visa","Work Experience Visa",
  "Graduate Trainee Visa","Au Pair Visa"]),
 ("P","volunteer-humanitarian","Volunteer & Humanitarian","","Volunteering, charity, NGO and aid work.",[
  "Volunteer Visa","Charity Worker Visa","NGO Worker Visa","Humanitarian Worker Visa",
  "International Aid Worker Visa","Development Worker Visa","Community Service Visa",
  "Disaster Relief Worker Visa","Social Worker Visa","Humanitarian Mission Visa"]),
 ("Q","maritime-aviation","Maritime & Aviation","","Seafarers, ship and flight crew, offshore workers.",[
  "Seafarer Visa","Ship Crew Visa","Vessel Crew Visa","Offshore Worker Visa",
  "Flight Attendant Work Route","Pilot Work Route","Ship Joining Visa","Marine Technician Route",
  "Port Worker Route","Offshore Oil Rig Worker Route"]),
 ("R","protection-exceptional","Protection & Exceptional Circumstances","","Refugee, asylum and humanitarian protection routes.",[
  "Refugee Protection","Asylum","Humanitarian Protection","Temporary Protected Status",
  "Human Trafficking Victim Visa","Crime Victim Visa","Witness Protection Immigration Route",
  "Stateless Person Residence Route","Emergency Humanitarian Entry","Special Immigration Visa",
  "Domestic Abuse Victim Immigration Route","Protected Person Family Reunification"]),
 ("S","retirement-long-stay","Retirement & Long-Stay","","Retirement, passive income and financially independent residence.",[
  "Retirement Visa","Pensioner Visa","Retiree Residence Permit","Financially Independent Person Visa",
  "Self-Sufficient Residence Visa","Non-Lucrative Residence Visa","Long-Term Resident Visa",
  "Private Means Residence Visa","Passive Income Residence Visa","Extended Stay Residence Visa"]),
 ("T","special-professional-household","Special Professional & Household","‍","Household staff, consultants and special talent.",[
  "Nanny Visa","Domestic Employee Accompanying Employer Visa","Personal Assistant Visa",
  "Private Household Staff Visa","Family Office Employee Route","Professional Consultant Visa",
  "Technical Specialist Visa","Expert Assignment Visa","Short-Term Business Assignment Visa",
  "Cross-Border Service Provider Route","Special Talent Visa"]),
]

# Part 5: formats & travel authorisations (not purpose-based types)
FORMATS = [
 "Electronic Visa (eVisa)","Visa on Arrival","Electronic Travel Authorisation (ETA)",
 "Electronic Travel Authorization (eTA)","Embassy-Issued Visa","Consular Visa","Sticker Visa",
 "Electronic Travel Permit","Visa Waiver","Visa-Free Entry","Border Crossing Card","Residence Visa",
 "National Long-Stay Visa","Schengen Short-Stay Visa","Regional Visa","Single-Entry Visa",
 "Double-Entry Visa","Multiple-Entry Visa","Re-Entry Visa","Exit and Re-Entry Permit",
]

# Part 6: immigration permits & services
PERMITS = [
 "Temporary Residence Permit","Permanent Residence Card","Residence Permit Renewal","Work Permit",
 "Employment Authorisation","Study Permit","Open Work Permit","Dependant Residence Permit",
 "Family Residence Permit","Investor Residence Permit","Digital Nomad Residence Permit",
 "Long-Term Residence Card","Biometric Residence Permit","Re-Entry Permit","Landing Permit",
 "Extension of Stay","Change of Immigration Status","Change of Visa Category","Visa Transfer",
 "Residence Status Renewal","Permanent Settlement Status","Citizenship by Naturalisation",
 "Citizenship by Descent","Citizenship by Investment","Citizenship Registration",
]

# Regions in prompt order: region -> [(name, iso2)]
REGIONS = [
 ("North America",[("United States","US"),("Canada","CA"),("Mexico","MX")]),
 ("Europe",[("United Kingdom","GB"),("Germany","DE"),("France","FR"),("Italy","IT"),("Spain","ES"),
   ("Portugal","PT"),("Netherlands","NL"),("Switzerland","CH"),("Sweden","SE"),("Norway","NO"),
   ("Denmark","DK"),("Ireland","IE"),("Poland","PL"),("Greece","GR"),("Austria","AT")]),
 ("Middle East",[("Saudi Arabia","SA"),("United Arab Emirates","AE"),("Qatar","QA"),("Oman","OM"),
   ("Kuwait","KW"),("Bahrain","BH"),("Jordan","JO"),("Turkey","TR")]),
 ("Asia",[("Pakistan","PK"),("India","IN"),("China","CN"),("Japan","JP"),("South Korea","KR"),
   ("Singapore","SG"),("Malaysia","MY"),("Thailand","TH"),("Indonesia","ID"),("Philippines","PH"),
   ("Vietnam","VN")]),
 ("Oceania",[("Australia","AU"),("New Zealand","NZ"),("Fiji","FJ")]),
 ("Africa",[("South Africa","ZA"),("Egypt","EG"),("Morocco","MA"),("Kenya","KE"),("Nigeria","NG"),
   ("Ghana","GH"),("Tanzania","TZ")]),
]

# Part 7: country-specific named routes (examples; verify current status officially)
NAMED_ROUTES = {
 "United States":["H-1B","H-2A","H-2B","L-1","O-1","P-1","R-1","F-1","M-1","J-1","E-1","E-2"],
 "United Kingdom":["Skilled Worker","Health and Care Worker","Global Talent","Innovator Founder",
   "Graduate","Youth Mobility","High Potential Individual"],
 "Canada":["Express Entry","Provincial Nominee","IEC","Start-up Visa","Study Permit","PGWP"],
 "Australia":["Subclass 189","Subclass 190","Subclass 482","Subclass 485","Subclass 491",
   "Subclass 500","Subclass 600","Subclass 820"],
 "New Zealand":["Accredited Employer Work Visa","Working Holiday","Skilled Migrant Category",
   "Active Investor Plus"],
 "Germany":["EU Blue Card","Opportunity Card","Skilled Immigration","Student Residence"],
 "United Arab Emirates":["Employment Residence","Green Visa","Golden Visa","Job Exploration Entry Permit"],
 "Saudi Arabia":["Work Visa","Family Visit","Business Visit","Tourist eVisa","Umrah","Hajj"],
 "Japan":["Specified Skilled Worker","Highly Skilled Professional","Technical Intern Training","Student"],
 "Singapore":["Employment Pass","S Pass","Work Permit","EntrePass","Student's Pass"],
 "Portugal":["D1","D2","D3","D4","D6","D7","D8","D9"],
 "France":["Talent Passport","Student","Visitor","Seasonal Worker","Working Holiday"],
}

# Official authority links, only well-known official entry points; no guessed URLs.
OFFICIAL_LINKS = {
 "United States":("U.S. Department of State, Visas","https://travel.state.gov/content/travel/en/us-visas.html"),
 "United Kingdom":("GOV.UK, Visas and immigration","https://www.gov.uk/browse/visas-immigration"),
 "Canada":("Canada.ca, Immigration and citizenship","https://www.canada.ca/en/services/immigration-citizenship.html"),
 "Australia":("Australian Government, Immigration and citizenship","https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing"),
 "New Zealand":("Immigration New Zealand","https://www.immigration.govt.nz/"),
 "Germany":("German Federal Foreign Office, Visa service","https://www.auswaertiges-amt.de/en/visa-service"),
 "United Arab Emirates":("UAE Government portal, Visa and Emirates ID","https://u.ae/en/information-and-services/visa-and-emirates-id"),
 "Saudi Arabia":("Saudi eVisa portal","https://visa.visitsaudi.com/"),
 "Japan":("Japan Ministry of Foreign Affairs, Visa","https://www.mofa.go.jp/j_info/visit/visa/index.html"),
 "Singapore":("Singapore ICA, Entering Singapore","https://www.ica.gov.sg/enter-transit-depart/entering-singapore"),
 "Portugal":("Portugal, Visa portal (MNE)","https://vistos.mne.gov.pt/en/"),
 "France":("France-Visas, official visa website","https://france-visas.gouv.fr/en/"),
}

GUIDES = [
 "Visa Application Process","Visa Requirements","Required Documents","Visa Fees",
 "Visa Processing Times","Visa Interview Preparation","Visa Rejection Reasons","Visa Appeal Process",
 "Visa Extension","Visa Renewal","Visa Status Tracking","Travel Insurance Guide","Immigration Guide",
]
IMMIGRATION = [
 "Permanent Residency","Skilled Immigration","Family Immigration","Employment Immigration",
 "Investment Immigration","Business Immigration","Citizenship & Naturalisation","Residence Permits",
 "Work Permits","Immigration Pathways",
]
RESOURCES = [
 "Latest Visa Updates","Immigration News","Country Guides","Visa Comparison","Document Checklists",
 "Frequently Asked Questions","Travel Resources","Visa Glossary",
]

# Visa Types mega-menu groups (prompt section 4): group -> [(label, category slug)]
MEGA_GROUPS = [
 ("Travel & Visitor Visas",[("Tourist Visa","travel-visitor"),("Visit Visa","travel-visitor"),
   ("Family Visit Visa","travel-visitor"),("Business Visitor Visa","business-commercial"),
   ("Multiple Entry Visa","travel-visitor"),("Short Stay Visa","travel-visitor"),
   ("Long Stay Visa","retirement-long-stay")]),
 ("Work & Employment Visas",[("Skilled Worker Visa","employment-work"),
   ("Temporary Work Visa","employment-work"),("Seasonal Worker Visa","employment-work"),
   ("Employer Sponsored Visa","employment-work"),("Healthcare Worker Visa","employment-work"),
   ("Domestic Worker Visa","employment-work"),("Graduate Work Visa","employment-work")]),
 ("Study & Education Visas",[("Student Visa","student-education"),
   ("University Visa","student-education"),("School Visa","student-education"),
   ("Research Visa","research-academic"),("Scholarship Visa","student-education"),
   ("Exchange Student Visa","student-education"),("Post Study Work Visa","employment-work")]),
 ("Family & Relationship Visas",[("Spouse Visa","family-relationship"),
   ("Partner Visa","family-relationship"),("Fiancé Visa","family-relationship"),
   ("Family Reunion Visa","family-relationship"),("Dependant Visa","family-relationship"),
   ("Parent Visa","family-relationship"),("Child Visa","family-relationship")]),
 ("Business & Investment Visas",[("Investor Visa","investment-entrepreneurship"),
   ("Entrepreneur Visa","investment-entrepreneurship"),("Startup Visa","investment-entrepreneurship"),
   ("Business Owner Visa","investment-entrepreneurship"),("Golden Visa","investment-entrepreneurship"),
   ("Digital Nomad Visa","freelance-remote-work")]),
 ("Religious & Pilgrimage Visas",[("Umrah Visa","religious-pilgrimage"),
   ("Hajj Visa","religious-pilgrimage"),("Religious Visit Visa","religious-pilgrimage")]),
 ("Other Visa Categories",[("Medical Visa","medical"),("Transit Visa","transit"),
   ("Retirement Visa","retirement-long-stay"),("Freelancer Visa","freelance-remote-work"),
   ("Journalist Visa","media-arts-entertainment"),("Diplomatic Visa","diplomatic-government"),
   ("Volunteer Visa","volunteer-humanitarian"),("Humanitarian Visa","volunteer-humanitarian"),
   ("Permanent Residence","permanent-residence-settlement")]),
]

POPULAR_COUNTRIES = ["United Kingdom","United States","Canada","Australia","Germany",
 "Saudi Arabia","United Arab Emirates","Japan"]


# ---------- 25 Dec 2026 upgrade: centralized URL / relationship maps ----------
# Short country URL codes: /<code>/ . Unique, predefined. uk/usa/uae are the
# familiar forms; the rest follow ISO-style two-letter codes (lowercase).
COUNTRY_CODES = {
 "United States":"usa","Canada":"ca","Mexico":"mx",
 "United Kingdom":"uk","Germany":"de","France":"fr","Italy":"it","Spain":"es",
 "Portugal":"pt","Netherlands":"nl","Switzerland":"ch","Sweden":"se","Norway":"no",
 "Denmark":"dk","Ireland":"ie","Poland":"pl","Greece":"gr","Austria":"at",
 "Saudi Arabia":"sa","United Arab Emirates":"uae","Qatar":"qa","Oman":"om",
 "Kuwait":"kw","Bahrain":"bh","Jordan":"jo","Turkey":"tr",
 "Pakistan":"pk","India":"in","China":"cn","Japan":"jp","South Korea":"kr",
 "Singapore":"sg","Malaysia":"my","Thailand":"th","Indonesia":"id",
 "Philippines":"ph","Vietnam":"vn",
 "Australia":"au","New Zealand":"nz","Fiji":"fj",
 "South Africa":"za","Egypt":"eg","Morocco":"ma","Kenya":"ke","Nigeria":"ng",
 "Ghana":"gh","Tanzania":"tz",
}

# Primary visa page slug per catalogue category (old slug -> /visas/<slug>/)
CATEGORY_VISA_SLUGS = {
 "travel-visitor":"tourist-visa","business-commercial":"business-visa",
 "religious-pilgrimage":"religious-visa","employment-work":"work-visa",
 "freelance-remote-work":"freelance-visa","student-education":"student-visa",
 "family-relationship":"family-visa","medical":"medical-visa","transit":"transit-visa",
 "investment-entrepreneurship":"investor-visa",
 "permanent-residence-settlement":"permanent-residence-visa",
 "diplomatic-government":"diplomatic-visa","media-arts-entertainment":"media-visa",
 "research-academic":"research-visa","training-exchange":"training-visa",
 "volunteer-humanitarian":"volunteer-visa","maritime-aviation":"maritime-visa",
 "protection-exceptional":"protection-visa","retirement-long-stay":"retirement-visa",
 "special-professional-household":"special-professional-visa",
}

# Dedicated visa pages: (slug, title, category old-slug, catalogue entry or "", blurb)
# First 20 are the category pages; the rest are high-demand type pages drawn
# from catalogue entries. Adding a row here creates the page automatically.
VISA_PAGES = [
 ("tourist-visa","Tourist Visa","travel-visitor","Tourist Visa","Holidays, sightseeing and short leisure stays."),
 ("business-visa","Business Visa","business-commercial","Business Visa","Meetings, conferences, trade and commercial visits."),
 ("religious-visa","Religious Visa","religious-pilgrimage","Religious Pilgrimage Visa","Pilgrimage, religious travel and religious work."),
 ("work-visa","Work Visa","employment-work","General Work Visa","Jobs, skilled work and employer sponsorship."),
 ("freelance-visa","Freelance Visa","freelance-remote-work","Freelancer Visa","Freelancers, remote workers and digital nomads."),
 ("student-visa","Student Visa","student-education","Student Visa","School, college, university and exchange study."),
 ("family-visa","Family Visa","family-relationship","Family Reunion Visa","Spouses, partners, children, parents and reunion."),
 ("medical-visa","Medical Visa","medical","Medical Visa","Treatment, surgery and medical travel."),
 ("transit-visa","Transit Visa","transit","Transit Visa","Passing through a country en route elsewhere."),
 ("investor-visa","Investor Visa","investment-entrepreneurship","Investor Visa","Investors, founders, startups and business owners."),
 ("permanent-residence-visa","Permanent Residence Visa","permanent-residence-settlement","Permanent Residency","Settlement and long-term residence pathways."),
 ("diplomatic-visa","Diplomatic Visa","diplomatic-government","Diplomatic Visa","Diplomats, officials and government delegations."),
 ("media-visa","Media Visa","media-arts-entertainment","Journalist Visa","Journalists, artists, performers and athletes."),
 ("research-visa","Research Visa","research-academic","Researcher Visa","Researchers, scientists, professors and scholars."),
 ("training-visa","Training Visa","training-exchange","Professional Training Visa","Training, apprenticeships and exchange programmes."),
 ("volunteer-visa","Volunteer Visa","volunteer-humanitarian","Volunteer Visa","Volunteering, charity, NGO and aid work."),
 ("maritime-visa","Maritime Visa","maritime-aviation","Seafarer Visa","Seafarers, ship crew, flight crew and offshore workers."),
 ("protection-visa","Protection Visa","protection-exceptional","Humanitarian Protection","Refugee, asylum and humanitarian protection."),
 ("retirement-visa","Retirement Visa","retirement-long-stay","Retirement Visa","Retirement, passive income and long stays."),
 ("special-professional-visa","Special Professional Visa","special-professional-household","Special Talent Visa","Household staff, consultants and special talent."),
 ("visit-visa","Visit Visa","travel-visitor","General Visitor Visa","General visits for tourism, family and friends."),
 ("family-visit-visa","Family Visit Visa","travel-visitor","Family Visit Visa","Visiting family members abroad for a short stay."),
 ("spouse-visa","Spouse Visa","family-relationship","Spouse Visa","Joining a spouse or partner abroad."),
 ("umrah-visa","Umrah Visa","religious-pilgrimage","Umrah Visa","Umrah pilgrimage travel to Saudi Arabia."),
 ("hajj-visa","Hajj Visa","religious-pilgrimage","Hajj Visa","Hajj pilgrimage travel to Saudi Arabia."),
 ("digital-nomad-visa","Digital Nomad Visa","freelance-remote-work","Digital Nomad Visa","Living abroad while working remotely online."),
 ("golden-visa","Golden Visa","investment-entrepreneurship","Golden Visa","Long-term residence linked to investment."),
 ("skilled-worker-visa","Skilled Worker Visa","employment-work","Skilled Worker Visa","Skilled jobs with employer sponsorship."),
]

# Combo basis: named route -> visa page slug. A /<code>/<visa-slug>/ combo page
# is generated ONLY where at least one catalogued named route maps to that
# visa slug for that country. Routes absent here (e.g. Portugal D9, whose
# purpose is not asserted in our catalogue) get a route page but no combo.
ROUTE_VISA_SLUGS = {
 "United States":{"H-1B":"work-visa","H-2A":"work-visa","H-2B":"work-visa","L-1":"work-visa",
  "O-1":"work-visa","P-1":"work-visa","R-1":"religious-visa","F-1":"student-visa",
  "M-1":"student-visa","J-1":"training-visa","E-1":"business-visa","E-2":"investor-visa"},
 "United Kingdom":{"Skilled Worker":"skilled-worker-visa","Health and Care Worker":"work-visa",
  "Global Talent":"work-visa","Innovator Founder":"investor-visa","Graduate":"work-visa",
  "Youth Mobility":"work-visa","High Potential Individual":"work-visa"},
 "Canada":{"Express Entry":"permanent-residence-visa","Provincial Nominee":"permanent-residence-visa",
  "IEC":"work-visa","Start-up Visa":"investor-visa","Study Permit":"student-visa","PGWP":"work-visa"},
 "Australia":{"Subclass 189":"permanent-residence-visa","Subclass 190":"permanent-residence-visa",
  "Subclass 482":"work-visa","Subclass 485":"work-visa","Subclass 491":"permanent-residence-visa",
  "Subclass 500":"student-visa","Subclass 600":"tourist-visa","Subclass 820":"spouse-visa"},
 "New Zealand":{"Accredited Employer Work Visa":"work-visa","Working Holiday":"work-visa",
  "Skilled Migrant Category":"permanent-residence-visa","Active Investor Plus":"investor-visa"},
 "Germany":{"EU Blue Card":"skilled-worker-visa","Opportunity Card":"work-visa",
  "Skilled Immigration":"work-visa","Student Residence":"student-visa"},
 "United Arab Emirates":{"Employment Residence":"work-visa","Green Visa":"retirement-visa",
  "Golden Visa":"golden-visa","Job Exploration Entry Permit":"work-visa"},
 "Saudi Arabia":{"Work Visa":"work-visa","Family Visit":"family-visit-visa",
  "Business Visit":"business-visa","Tourist eVisa":"tourist-visa","Umrah":"umrah-visa",
  "Hajj":"hajj-visa"},
 "Japan":{"Specified Skilled Worker":"skilled-worker-visa",
  "Highly Skilled Professional":"skilled-worker-visa",
  "Technical Intern Training":"training-visa","Student":"student-visa"},
 "Singapore":{"Employment Pass":"work-visa","S Pass":"work-visa","Work Permit":"work-visa",
  "EntrePass":"investor-visa","Student's Pass":"student-visa"},
 "Portugal":{"D1":"work-visa","D2":"investor-visa","D3":"skilled-worker-visa",
  "D4":"student-visa","D6":"family-visa","D7":"retirement-visa","D8":"digital-nomad-visa"},
 "France":{"Talent Passport":"work-visa","Student":"student-visa","Visitor":"visit-visa",
  "Seasonal Worker":"work-visa","Working Holiday":"work-visa"},
}

# Authors and tags registry (articles reference these by slug/name).
AUTHORS = {"whyvisa-team":{"name":"WhyVisa Team",
  "bio":"The WhyVisa.com editorial team. We organise visa categories, named routes and "
        "official resources, and never publish fees, times or eligibility until verified "
        "against the official immigration authority."}}
TAGS = ["application process","requirements","documents","fees","processing times",
 "interview","refusal","appeal","extension","renewal","status tracking","travel insurance",
 "immigration","official sources","checklist"]
LAST_REVIEWED = "25 December 2026"
