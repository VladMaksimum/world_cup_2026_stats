import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


class DataMaster():
    def __init__(self, data_pathes: dict[str, str]) -> None:
        pd.set_option("display.max_columns", None)

        self.matches = pd.read_csv(data_pathes['matches'], parse_dates=['date'])
        self.teams = pd.read_csv(data_pathes['teams'])

        if __name__ == "__main__":
            print('                rows x columns')
            print(f'Matches loaded: {self.matches.shape[0]} x {self.matches.shape[1]}')
            print(f'Teams loaded: {self.teams.shape[0]} x {self.teams.shape[1]}')
    
    def check_data(self) -> None:
        print("Missing values in mathes table")
        print(self.matches.isna().sum()[self.matches.isna().sum() > 0])
        print("Missing values in teams table")
        print(self.teams.isna().sum()[self.teams.isna().sum() > 0])
    
    def clean_data(self) -> None:
        self.matches['total_goals'] = self.matches['score_1'] + self.matches['score_2']
        self.matches['goal_diff'] = abs(self.matches['score_1'] - self.matches['score_2'])
        self.matches['is_draw'] = self.matches['winner'].eq('Draw') 
        self.matches['stage'] = pd.Categorical(self.matches['stage'], categories=['Group Stage', 
                                                                    'Round of 32',
                                                                    'Round of 16',
                                                                    'Quarterfinal',
                                                                    'Semifinal',
                                                                    'Third place',
                                                                    'Final'], ordered=True)

        print("Added columns: total_goals, goal_diff, is_draw")
    
    def gloabal_metrics(self) -> pd.DataFrame:
        n_matches = len(self.matches)
        n_teams = len(self.teams)
        n_goals = self.matches['total_goals'].sum()
        avg_goals = self.matches['total_goals'].mean()
        n_draws = self.matches['is_draw'].sum()
        n_penalties = (self.matches['decided_by_penalties'] == 'Yes').sum()
        date_range = f'From {self.matches['date'].min().date()} to {self.matches['date'].max().date()}'

        summary = pd.DataFrame({
            'Metric': ['Matches played', 'Teams', 'Total goals', 'Goals per match', 'Draws', 'Penalty series', 'Date range'],
            'Value': [n_matches, n_teams, n_goals, avg_goals, n_draws, n_penalties, date_range]
        })

        return summary
    
    def analyze_goals(self) -> None: # plans: goals diff stat
        fig, axes = plt.subplots(2, 2, figsize=(13, 20), layout='constrained')

        goals_counts = self.matches['total_goals'].value_counts().sort_index()
        axes[0, 0].bar(goals_counts.index, goals_counts.values, width=0.7)
        axes[0, 0].set_title('Goals per match')
        axes[0, 0].set_xlabel('Total goals in match')
        axes[0, 0].set_ylabel('Number of matches')
        axes[0, 0].set_xticks(range(0, goals_counts.index.max() + 1))

        stage_goals = self.matches.groupby('stage', observed=True)['total_goals'].mean()
        axes[0, 1].bar(stage_goals.index.astype(str), stage_goals.values, width=0.6)
        axes[0, 1].set_title('Average goals per match by stage')
        axes[0, 1].set_ylabel('Avg. total goals')

        goals_diff_count = self.matches['goal_diff'].value_counts().sort_index()
        axes[1, 0].bar(goals_diff_count.index, goals_diff_count.values, width=0.7)
        axes[1, 0].set_title('Goals difference per match')
        axes[1, 0].set_xlabel('Goals diffrence in match')
        axes[1, 0].set_ylabel('Number of matches')
        axes[1, 0].set_xticks(range(0, goals_diff_count.index.max() + 1))

        stage_goals_diff = self.matches.groupby('stage', observed=True)['goal_diff'].mean()
        axes[1, 1].bar(stage_goals_diff.index.astype(str), stage_goals_diff.values, width=0.6)
        axes[1, 1].set_title('Average goals difference per match by stage')
        axes[1, 1].set_ylabel('Avg. goals difference')

        
        top_scoring = self.matches.sort_values('total_goals', ascending=False)[
            ['date', 'stage', 'team_1', 'score_1', 'score_2', 'team_2', 'total_goals']
        ].head(5).reset_index(drop=True)

        print(top_scoring)
        plt.savefig("goals.png")
    
    def teams_form(self) -> pd.DataFrame:
        team_lookup = self.teams.set_index('team')['confederation'].to_dict()

        records = []
        for _, r in self.matches.iterrows():
            for team, opp, gf, ga in [(r['team_1'], r['team_2'], r['score_1'], r['score_2']),
                                      (r['team_2'], r['team_1'], r['score_2'], r['score_1'])]:
                result = 'Win' if gf > ga else ('Lost' if gf < ga else 'Draw')
                records.append({'team': team, 'confederation': team_lookup.get(team), 
                                'goals_for': gf, 'goals_against': ga, 'result': result})
        
        teams_form = pd.DataFrame(records)

        return teams_form
    
    def analayze_confederations(self) -> None:
        # Get data
        
        teams_form = self.teams_form()
        confed_stats = teams_form.groupby('confederation').agg(
            matches=('result', 'count'),
            wins=('result', lambda s: (s == 'Win').sum()),
            draws=('result', lambda s: (s == 'Draw').sum()),
            losses=('result', lambda s: (s == 'Lost').sum()),
            goals_for=('goals_for', 'sum'),
            goals_against=('goals_against', 'sum')
        )
        confed_stats['win_rate'] = (confed_stats['wins'] / confed_stats['matches'] * 100).round(1)
        confed_stats['goals_diff'] = confed_stats['goals_for'] - confed_stats['goals_against']
        confed_stats = confed_stats.sort_values('win_rate', ascending=False)

        print(confed_stats)

        # Draw gpaphics
        fig, axes = plt.subplots(1, 2, figsize=(13, 5))

        order = confed_stats.index
        axes[0].barh(order, confed_stats['win_rate'])
        axes[0].set_title('Win rate by confederation')
        axes[0].set_xlabel('Win rate (%)')
        axes[0].invert_yaxis()

        axes[1].barh(order, confed_stats['goals_diff'])
        axes[1].set_title('Goal differance by confedderation')
        axes[1].set_xlabel('Goals differance')
        axes[1].invert_yaxis()

        plt.savefig("confs.png")
        
        progress = self.progress()
        confed_progress = progress.groupby('confederation')['rounds_survived'].mean().sort_values(ascending=False)
        confed_progress = confed_progress.rename('avg_rounds_survived').round(2)
        confed_progress.to_frame()

    def progress(self) -> pd.DataFrame:
        progress = self.teams.copy()
        stage_order = {'Group Stage': 1, 
                       'Round of 32': 2, 
                       'Round of 16': 3, 
                       'Quarterfinal': 4, 
                       'Semifinal': 5,
                        'Final': 6}
        progress['rounds_survived'] = progress['eliminated_round'].map(stage_order).fillna(4)

        return progress
    
    def analyze_hosts_debutants(self) -> None:
        host_teams = self.teams[self.teams['host_nation'] == 'Yes']['team'].to_list()
        debut_teams = self.teams[self.teams['world_cup_debut'] == 'Yes']['team'].to_list()

        print(f'Host nations: {host_teams}')
        print(f'World Cup debutants: {debut_teams}')

        teams_form = self.teams_form()
        host_form = teams_form[teams_form['team'].isin(host_teams)]
        host_summary = host_form.groupby('team').agg(
            matches=('result', 'count'),
            wins=('result', lambda s: (s == 'Win').sum()),
            draws=('result', lambda s: (s == 'Draw').sum()),
            losses=('result', lambda s: (s == 'Lost').sum()),
            goals_for=('goals_for', 'sum'),
            goals_against=('goals_against', 'sum')
        )

        host_summary['eliminated_round'] = host_summary.index.map(self.teams.set_index('team')['eliminated_round'])
        print(host_summary)

        debut_form = teams_form[teams_form['team'].isin(debut_teams)]
        debut_summary = debut_form.groupby('team').agg(
            matches=('result', 'count'),
            wins=('result', lambda s: (s == 'Win').sum()),
            draws=('result', lambda s: (s == 'Draw').sum()),
            losses=('result', lambda s: (s == 'Lost').sum()),
            goals_for=('goals_for', 'sum'),
            goals_against=('goals_against', 'sum')
        )

        debut_summary['eliminated_round'] = debut_summary.index.map(self.teams.set_index('team')['eliminated_round'])
        print(debut_summary)


    def penalty_stats(self) -> None:
        penalties = self.matches[self.matches['decided_by_penalties'] == 'Yes'][
            ['date', 'stage', 'team_1', 'score_1', 'score_2', 'team_2', 'notes']
        ].reset_index(drop=True)

        print(penalties)

        pct = len(penalties) / len(self.matches[self.matches['stage'] != 'Group Stage']) * 100
        print(f"Percantage of penalty series in play-off: {pct:.1f}%")
    
    def group_tables(self) -> dict:
        group_matches = self.matches[self.matches['stage'] == 'Group Stage']
        tables = {}

        for grp, gteams in self.teams.groupby('group'):
            rows = {team: {'P': 0, 'W': 0, 'D': 0, 'L': 0, 'GF': 0, 'GA': 0, 'Pts': 0} for team in gteams['team']}
            gm = group_matches[group_matches['group'] == grp]

            for _, r in gm.iterrows():
                t1, t2, s1, s2 = r['team_1'], r['team_2'], r['score_1'], r['score_2']

                for team, gf, ga in [(t1, s1, s2), (t2, s2, s1)]:
                    rows[team]['P'] += 1
                    rows[team]['GF'] += gf
                    rows[team]['GA'] += ga

                    if gf > ga:
                        rows[team]['W'] += 1
                        rows[team]['Pts'] += 3
                    elif gf < ga:
                        rows[team]['L'] += 1
                    else:
                        rows[team]['D'] += 1
                        rows[team]['Pts'] += 1
            table = pd.DataFrame(rows).T
            table['GD'] = table['GF'] - table['GA']
            table = table.sort_values(['Pts', 'W', 'D'], ascending=False)
            tables[grp] = table[['P', 'W', 'D', 'L', 'GF', 'GA', 'Pts']]
        return tables

    def analyze_groups(self) -> None:
        fig, ax = plt.subplots(figsize=(10,5))
        group_tables = self.group_tables()

        group_winners_pts = {g: t.iloc[0]['Pts'] for g, t in group_tables.items()}
        groups_sorted = sorted(group_winners_pts, key=lambda g: -group_winners_pts[g])
        ax.bar(groups_sorted, [group_winners_pts[g] for g in groups_sorted])
        ax.set_title('Groups Winner - Points')
        ax.set_xlabel('Group')
        ax.set_ylabel('Points')

        plt.savefig("groups.png")
    

    def analyze_knockout(self) -> None:
        knockout_stages = ['Round of 32', 'Round of 16', 'Quarterfinal', 'Semifinal', 'Final']
        remaining_by_conf = {}
        progress = self.progress()

        for stage, cutoff_order in zip(knockout_stages, [2, 3, 4, 5, 6]):
            still_in = progress[progress['rounds_survived'] >= cutoff_order]
            remaining_by_conf[stage] = still_in['confederation'].value_counts()
        
        remaining_df = pd.DataFrame(remaining_by_conf).fillna(0).astype(int)
        remaining_df['Group Stage'] = self.teams['confederation'].value_counts()
        remaining_df = remaining_df[['Group Stage', 'Round of 32', 'Round of 16', 'Quarterfinal', 'Semifinal', 'Final']]

        print(remaining_df)

        fig, ax = plt.subplots(figsize=(10,5))
        remaining_df.plot(kind='bar', ax=ax, width=0.75)
        ax.set_title('Teams Remaining by Confederations, per Stage')
        ax.set_ylabel('Number of teams')
        ax.set_xlabel('Confederation')
        plt.savefig("playoff")        