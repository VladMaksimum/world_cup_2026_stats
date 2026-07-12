from DataMaster import DataMaster

paths = {
    'matches': "data/matches.csv",
    'teams': "data/teams.csv"
}

master = DataMaster(paths)
master.clean_data()
#print(master.gloabal_metrics())
#master.analyze_goals()
#master.analayze_confederations()
#master.analyze_hosts_debutants()
#master.penalty_stats()
#master.analyze_groups()
#master.analyze_knockout()