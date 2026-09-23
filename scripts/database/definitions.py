POLITY = 'Classical Athens'

CRITERIA = [{'axis': 'c_ownership_status', 'label': 'Free', 'positive': 'free', 'negative': ['enslaved', 'freed']},
 {'axis': 'c_ancestry', 'label': 'Native-born', 'positive': 'native', 'negative': ['foreign']},
 {'axis': 'c_residence', 'label': 'Resident', 'positive': 'resident', 'negative': ['foreign', 'non_resident']},
 {'axis': 'c_sex', 'label': 'Male', 'positive': 'male', 'negative': ['female']},
 {'axis': 'c_age', 'label': 'Adult', 'positive': 'adult', 'negative': ['child', 'minor']},
 {'axis': 'c_wealth', 'label': 'Wealthy', 'positive': 'high', 'negative': ['low']}]

RIGHTS_CATEGORIES = {'Political': ['Voting in the assembly',
               'Speaking in the assembly',
               'Eligibility for public office',
               'Eligibility for jury service',
               'Deliberative authority'],
 'Legal': ['Right to a trial', 'Protection from judicial torture', 'Protection from private assault'],
 'Economic': ['Inheriting property',
              'Owning and retaining property',
              'Right to engage in business',
              'Exemption from taxes'],
 'Religious & family': ['Participation in sacred rites',
                        'Right to a dowry',
                        'Freedom of choice in marriage',
                        'Right to marry a citizen'],
 'Military': ['Possession of arms', 'Exemption from military service', 'Eligibility for military command']}

ARCHETYPE_GROUPS = {'Wealthy citizen man': ['Free', 'Native-born', 'Resident', 'Male', 'Adult', 'Wealthy'],
 'Poor citizen man': ['Free', 'Native-born', 'Resident', 'Male', 'Adult'],
 'Citizen youth': ['Free', 'Native-born', 'Resident', 'Male'],
 'Citizen woman': ['Free', 'Native-born', 'Resident', 'Adult'],
 'Wealthy metic': ['Free', 'Resident', 'Male', 'Adult', 'Wealthy'],
 'Metic': ['Free', 'Resident', 'Male', 'Adult'],
 'Freedman': ['Free', 'Resident', 'Male'],
 'Slave': ['Resident']}

POPULATION = {'Wealthy citizen man': 30,
 'Poor citizen man': 110,
 'Citizen youth': 60,
 'Citizen woman': 140,
 'Wealthy metic': 18,
 'Metic': 55,
 'Freedman': 25,
 'Slave': 160}
