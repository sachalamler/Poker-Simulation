import random as rd
from itertools import combinations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.table import Table
from matplotlib.patches import Ellipse
import copy



# afficher les mises de chaque joueur
# faire en sorte que les mises dépendent et du porte monnaie de chacun 
# et de leur chance de gagner
#idem pour les fold et les all in
# changer le minimum raise en random dès que tout est bon
# distinguer sur la visu les blindes et les mises
# changer les conditions dans play_betting_round

# a revoir en gros ligne raise_bet else + au dessus
# pas sur, mais des que t'as 0 tu vires meme en pleine partie à voir

class Card :
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
        
    def __repr__(self):
        return f"{self.rank} of {self.suit}"
    
class Deck : 
    def __init__(self):
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
        suits = ['Hearts', 'Diamonds', 'Spades', 'Clubs']
        self.cards = [Card(rank, suit) for rank in ranks for suit in suits]
        
    def shuffle(self):
        rd.shuffle(self.cards)
        
    def deal(self, num=1):
        return [self.cards.pop() for _ in range(num)]
    
class Player : 
    def __init__(self, name, chips=1000, behavior='random'):
        self.name = name
        self.chips = chips
        self.hand = []
        self.in_game = True
        self.behavior = behavior
        self.current_bet = 0
        
    def show_hand(self):
        return f"{self.name} : {' '.join([str(card) for card in self.hand])}"
        
    def receive_cards(self, cards):
        self.hand.extend(cards)
        
    def make_decision(self, current_bet, game, min_raise=10):
        # If the player does not have enough chips, he has to fold
        if self.chips < current_bet:
            self.fold()
            return 'fold'
        
        # If the player is not in the game, he automatically folds
        if not self.in_game:
            return 'fold'
        decision=None
        
        #MC behavior
        if self.behavior == 'montecarlo':
            decisions = ["call", "raise", "fold"]
            if self.chips > current_bet :
                decisions.append("all-in")
                
            expected_gains = {}
            for decision in decisions:
                expected_gains[decision] = game.simulate_decision_monte_carlo(self, decision)
                
            best_decision = max(expected_gains, key=expected_gains.get)
            print(f"[MC] Best decision for {self.name}: {best_decision} (EV = {expected_gains[best_decision]})")
            decision = best_decision
        else :
            #Agressive behavior
            if self.behavior == 'aggressive':
                if current_bet == 0 or rd.random() > 0.4:
                    decision = 'raise'
                else:
                    decision = 'call'

            #Passive behavior
            elif self.behavior == 'passive':
                if current_bet == 0 or rd.random() > 0.6:
                    decision = 'call'
                else:
                    decision = 'fold'
        
            #Random behavior
            else:
                decision = rd.choice(['call', 'raise', 'fold'])
                                      
        if decision == 'call':
            self.call(current_bet, game)
        elif decision == 'raise':
            raise_amount = current_bet + min_raise
            if self.chips >= raise_amount:
                self.raise_bet(raise_amount, game)
            else : 
                self.all_in(game)
            #self.raise_bet(current_bet)
        elif decision == 'fold':
            self.fold()
        elif decision == 'all-in':
            self.all_in(game)
            
        return decision
    
    def call(self, current_bet, game):
        #amount = current_bet - self.current_bet
        amount_to_call = current_bet - self.current_bet
        print(f"[DEBUG] {self.name} attempting to call. Current bet: {self.current_bet}, Target bet: {current_bet}, Amount to call: {amount_to_call}, Chips: {self.chips}")

        # Validation stricte avant toute action
        total_before_call = sum(player.chips for player in game.players) + game.pot
        if total_before_call != game.total_chips:
            print(f"[ERROR] Discrepancy detected before call: {total_before_call} != {game.total_chips}")
            raise ValueError("Discrepancy detected before call.")
            
        if amount_to_call <= 0:
            print(f"[DEBUG] {self.name} calls with 0. No chips deducted.")
            return  # Aucun ajout au pot si le montant à appeler est nul
        
        if amount_to_call <= self.chips:
            self.chips -= amount_to_call
            self.current_bet += amount_to_call
            game.update_pot(amount_to_call)
            print(f"[DEBUG] {self.name} calls successfully. Remaining chips: {self.chips}, New current bet: {self.current_bet}")
        else:
            print(f"[DEBUG] {self.name} does not have enough chips to call. Going all-in.")
            self.all_in(game)
            
        # Validation stricte après la mise à jour
        total_after_call = sum(player.chips for player in game.players) + game.pot
        if total_after_call != game.total_chips:
            print(f"[ERROR] Discrepancy detected after call: {total_after_call} != {game.total_chips}")
            raise ValueError("Discrepancy detected after call.")
            
    #def raise_bet(self, current_bet, game):
    def raise_bet(self, raise_amount, game):
        #raise_amount = current_bet + rd.randint(1,50)
        difference = raise_amount - self.current_bet
        print(f"[DEBUG] {self.name} attempting to raise. Current bet: {self.current_bet}, Raise amount: {raise_amount}, Difference: {difference}, Chips: {self.chips}")

        if difference > 0 and difference <= self.chips:
            self.chips -= difference
            self.current_bet = raise_amount
            game.update_pot(difference)
            print(f"[DEBUG] {self.name} raises successfully. Remaining chips: {self.chips}, New current bet: {self.current_bet}")
        elif difference > self.chips :
            print(f"[DEBUG] {self.name} cannot cover full raise. Going all-in.")
            self.all_in(game)#A REVOIR
        else:
            print(f"[ERROR] Invalid raise by {self.name}: Difference = {difference}, Chips = {self.chips}")

            
    def fold(self):
        if not self.in_game:
            print(f"{self.name} has already folded.")
            return
        self.in_game = False
        print(f"{self.name} folds. Current chips: {self.chips}")
        #Les mises actuelles restent dans le pot
        #self.current_bet = 0
        
    def all_in(self, game):
        """Player goes all-in."""
        all_in_amount = self.chips
        print(f"[DEBUG] {self.name} goes all-in with {all_in_amount} chips.")
    
        game.update_pot(all_in_amount)  # Ajoute tout au pot via PokerGame
        self.current_bet += all_in_amount
        self.chips = 0
        print(f"[DEBUG] {self.name} all-in complete. Pot: {game.pot}, Current Bet: {self.current_bet}, Remaining Chips: {self.chips}")

        # Validation après la mise à jour
        total_chips_in_game = sum(player.chips for player in game.players) + game.pot
        if total_chips_in_game != game.total_chips:
            print(f"[ERROR] Discrepancy detected after all-in: {total_chips_in_game} != {game.total_chips}")
            print(f"Pot: {game.pot}, Players: {[p.chips for p in game.players]}")
            raise ValueError("All-in action caused an inconsistency.")
        
class PokerGame :
    def __init__(self, players):
        self.players = players
        self.deck = Deck()
        self.deck.shuffle()
        self.public_cards = []
        self.pot =0
        self.dealer_position = 0 #Dealer position changes each round
        self.total_chips = sum(player.chips for player in players) #Total fixed chips

    def debug_state(self, message=""):
        print(f"[DEBUG STATE] {message}")
        print(f"Pot: {self.pot}, Total chips: {sum(p.chips for p in self.players)}, Player states:")
        for p in self.players:
            print(f"  - {p.name}: Chips = {p.chips}, Current Bet = {p.current_bet}, In Game = {p.in_game}")


    def set_blinds(self, small_blind=5, big_blind=10):
        print("\n--- Blinds Raisings ---")
        small_blind_pos = (self.dealer_position +1)%len(self.players)
        big_blind_pos = (self.dealer_position +2)%len(self.players)
        
        small_blind_player = self.players[small_blind_pos]
        big_blind_player = self.players[big_blind_pos]
        
        small_blind_player.current_bet = small_blind
        big_blind_player.current_bet = big_blind
        small_blind_player.chips -= small_blind
        big_blind_player.chips -= big_blind
        
        self.pot += small_blind + big_blind
        
        print(f"Set blinds: {small_blind_player.name} (small blind = {small_blind})")
        print(f"Set blinds: {big_blind_player.name} (big blind = {big_blind})")
        print(f"Pot after blinds: {self.pot}")
        print(f"Chips after blinds: {[player.name + ': ' + str(player.chips) for player in self.players]}")

        
        #visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
        
        return small_blind_pos, big_blind_pos
        
        
    def deal_private_cards(self):
        print("\n--- Dealing of the private cards ---")
        
        # Clear previous hands
        for player in self.players:
            player.hand=[]
            
        for player in self.players:
            player.receive_cards(self.deck.deal(2))
            print(player.show_hand())
        #visualize_poker_table(self.players, self.public_cards, self.pot, 
                      #self.dealer_position, small_blind_pos, 
                      #big_blind_pos)        
            
    def play_betting_round(self, starting_position=0) : 
        print("\n--- Beginning of a betting round ---")
        print(f"[DEBUG] Initial pot: {self.pot}")
        print(f"[DEBUG] Initial bets: {[f'{player.name}: {player.current_bet}' for player in self.players]}")
        self.debug_state("Initial state at the beginning of betting round")
        
        current_bet = max(player.current_bet for player in self.players if player.in_game)
        betting_order = self.players[starting_position:] + self.players[:starting_position]
    
        for player in betting_order:
            if not player.in_game:
                print(f"[DEBUG] {player.name} is out of the game.")
                continue
            
            print(f"[DEBUG] {player.name}'s turn. Current chips: {player.chips}, Current bet: {player.current_bet}, Current pot: {self.pot}")
            #previous_bet = player.current_bet
            decision = player.make_decision(current_bet, self)
            print(f"[DEBUG] {player.name} decision: {decision}")
            
            #if decision == 'fold':
                #print(f"{player.name} folds.")
                #player.in_game=False
                #continue
            #elif decision == 'call':
                #amount_to_call = current_bet - player.current_bet
                #if player.chips >= amount_to_call:
                    #player.chips -= amount_to_call
                    #self.pot += amount_to_call
                    #player.current_bet = current_bet
                    #print(f"{player.name} calls with {amount_to_call}. Remaining chips: {player.chips}, Pot: {self.pot}")
                # If player can't call he goes all-in !!!!!!!!!!!! to be reviewed
                #else : 
                    #self.pot += player.chips 
                    #player.current_bet += player.chips 
                    #player.chips = 0
                    #print(f"{player.name} goes all-in with {player.current_bet}. Pot: {self.pot}")
                #player.call(current_bet)
            
            #elif decision == 'raise' :
                #raise_amount = current_bet + 10 # to change also its a minimum raise
                #if player.chips >= raise_amount - player.current_bet:
                    #difference = raise_amount - player.current_bet
                    #self.pot += difference 
                    #player.chips -= difference
                    #player.current_bet = raise_amount 
                    #current_bet = raise_amount #Updating the current bet for following players
                    #print(f"{player.name} raises to {raise_amount}. Remaining chips: {player.chips}, Pot: {self.pot}")
                # If player can't afford a full raise, they go all in !!!! to be reviewed
                #else : 
                    #self.pot += player.chips 
                    #player.current_bet += player.chips 
                    #player.chips = 0
                    #print(f"{player.name} raises all-in with {player.current_bet}. Pot: {self.pot}")
                #player.raise_bet(current_bet)
            
            #Adding the player's current bet to the pot
            #self.pot += player.current_bet
            
            self.debug_state(f"After {player.name}'s decision : {decision}")
            
            # Vérification des incohérences
            total_chips_in_game = sum(p.chips for p in self.players) + self.pot
            if total_chips_in_game != self.total_chips:
                print(f"[ERROR] Discrepancy detected: {total_chips_in_game} != {self.total_chips}")
                print(f"[DEBUG] Players' chips: {[f'{p.name}: {p.chips}' for p in self.players]}, Pot: {self.pot}")
                raise ValueError(f"Incorrect chips: {total_chips_in_game} != {self.total_chips}")
            
            #added_to_pot = player.current_bet - previous_bet 
            #if added_to_pot >0:
                #print(f"[DEBUG] Adding {added_to_pot} to the pot from {player.name}'s action.")
                #self.pot += added_to_pot  # Mettez à jour le pot directement ici pour éviter les doublons.

            #Check if there is only a single player left in the game
            remaining_players = [p for p in self.players if p.in_game]
            #print(f"Remaining players: {[p.name for p in remaining_players]}")

            if len(remaining_players)==1:
                winner = remaining_players[0]
                print(f"{winner.name} wins the pot of {self.pot} as others folded.")
                winner.chips += self.pot
                #print(f"{winner.name} wins. New chip count: {winner.chips}")
                self.pot = 0
                self.reset_bets()  # Reset bets for all players
                #print(f"Pot reset. Winner's chips: {winner.name} = {winner.chips}")

                return 'winner_declared'
                    
        #visualize_game(self.players, self.public_cards, self.pot)                    
        
        self.equal_bets()
        #print(f" Total bet in the pot after betting round : {self.pot}")
        #print(f"Bets after round: {[player.name + ': ' + str(player.current_bet) for player in self.players]}")
        print(f"[DEBUG] Total pot after betting round: {self.pot}")
        self.reset_bets()
        
    def equal_bets(self):
        print("\n--- Equalizing bets ---")

        max_bet = max(player.current_bet for player in self.players if player.in_game)
        for player in self.players:
            if player.in_game and player.current_bet < max_bet : 
                difference = max_bet - player.current_bet
                if difference <=0:
                    continue
                if player.chips >= difference:
                    player.chips -= difference
                    player.current_bet = max_bet
                    self.update_pot(difference)
                    print(f"{player.name} equalizes bet to {max_bet}. Chips: {player.chips}, Pot: {self.pot}")
                else : 
                    player.fold()
                    print(f"{player.name} folds due to insufficient chips to match {max_bet}.")

        #visualize_game(self.players, self.public_cards, self.pot)
    
    def change_dealer(self):
        self.dealer_position = (self.dealer_position +1) %len(self.players)
        print(f"\n--- Dealer changes to {self.players[self.dealer_position].name} ---")
        #visualize_game(self.players, self.public_cards, self.pot)

    def reveal_hands(self):
        print("\n--- Hands reveal : ---")
        for player in self.players:
            if player.in_game:
                print(player.show_hand())
        #visualize_game(self.players, self.public_cards, self.pot)

            
    def deal_flop(self):
        #small_blind_pos, big_blind_pos = self.set_blinds()
        # Dealing of first 3 public cards - Flop Round
        self.public_cards.extend(self.deck.deal(3))
        print("Flop Round : ", self.public_cards)
        print("\n--- Flop Round ---")
        print(f" Public cards : {self.public_cards}")
        #visualize_poker_table(self.players, self.public_cards, self.pot, 
                              #self.dealer_position, small_blind_pos, big_blind_pos)
        
        
    def deal_turn(self):
        #small_blind_pos, big_blind_pos = self.set_blinds()
        # Dealing of the next public card - Turn Round
        self.public_cards.extend(self.deck.deal(1))
        print("Turn Round : ", self.public_cards)
        print("\n--- Turn Round ---")
        print(f" Public cards : {self.public_cards}")
        #visualize_poker_table(self.players, self.public_cards, self.pot, 
                              #self.dealer_position, small_blind_pos, big_blind_pos)

        
    def deal_river(self):
        #small_blind_pos, big_blind_pos = self.set_blinds()
        # Dealing of the next public card - River Round
        self.public_cards.extend(self.deck.deal(1))
        print("River Round : ", self.public_cards)
        print("\n--- River Round ---")
        print(f" Public cards : {self.public_cards}")
        #visualize_poker_table(self.players, self.public_cards, self.pot, 
                              #self.dealer_position, small_blind_pos, big_blind_pos)
        
    def reset_deck(self):
        self.deck = Deck()
        self.deck.shuffle()
        self.public_cards = []
        
    def reset_bets(self):
        print("\n--- Resetting bets ---")

        for player in self.players:
            print(f"Resetting {player.name}'s bet from {player.current_bet} to 0")
            #if player.current_bet>0:
                #self.update_pot(player.current_bet)
            player.current_bet = 0
    
    def update_pot(self, amount):
        print(f"[DEBUG] Attempting to update pot. Initial pot: {self.pot}, Amount to add: {amount}")

            # Validation avant mise à jour
        total_before_update = sum(player.chips for player in self.players) + self.pot
        if total_before_update != self.total_chips:
            print(f"[ERROR] Discrepancy detected before pot update: {total_before_update} != {self.total_chips}")
            print(f"Pot: {self.pot}, Players: {[player.chips for player in self.players]}")
            raise ValueError("Discrepancy detected before updating the pot.")
        
        if amount <= 0:
            print(f"[DEBUG] Invalid pot update: {amount}. No changes made. Current pot: {self.pot}")
            return
        if amount > sum(player.chips for player in self.players):
            raise ValueError(f"[ERROR] Trying to add more chips ({amount}) than available in the game.")
    
        print(f"[DEBUG] Updating pot. Initial pot: {self.pot}, Amount to add: {amount}")
        self.pot += amount
        
            # Validation après mise à jour
        total_after_update = sum(player.chips for player in self.players) + self.pot
        if total_after_update != self.total_chips:
            print(f"[ERROR] Discrepancy detected after pot update: {total_after_update} != {self.total_chips}")
            print(f"Pot: {self.pot}, Players: {[player.chips for player in self.players]}")
            raise ValueError("Discrepancy detected after updating the pot.")

        print(f"[DEBUG] Pot updated. New pot: {self.pot}")
        
    def verify_total_chips(self):
        total_chips_in_game = sum(player.chips for player in self.players) + self.pot
        if total_chips_in_game != self.total_chips:
            raise ValueError(f"Discrepancy detected: {total_chips_in_game} != {self.total_chips}")

        
    def play_round(self):
        self.reset_deck()
        small_blind_pos, big_blind_pos = self.set_blinds()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        self.deal_private_cards()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        # 1st betting round before cards dealt
        if self.play_betting_round(starting_position=(self.dealer_position +3) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            return
        print("Game after the 1st dealing round")
        
        # Flop (3 public cards)
        self.deal_flop()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
        print("Game after the flop round")
        
        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
            return
        
        # Turn ( +1 public card)
        self.deal_turn()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
            return
        print("Game after the turn round")
        
        # River ( +1 public card, FINAL)
        self.deal_river()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
            return
        print("Game after the river round")

        # reveal hands & winner declared
        self.reveal_hands()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        winner=self.determine_winner()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
        print(f"The winner is : {winner.name} with the hand : {winner.best_hand}")
        winner.chips += self.pot
        print(f"{winner.name} wins the pot of {self.pot}. Total chips: {winner.chips}")

        self.pot = 0
        
        # Vérification stricte des jetons totaux après redistribution
        total_chips_in_game = sum(player.chips for player in self.players) + self.pot
        if total_chips_in_game != self.total_chips:
            raise ValueError(f"Incorrect chips : {total_chips_in_game} != {self.total_chips}")
        
        # Checking that a player does not have chips that exceed what's possible
        if winner.chips > self.total_chips:
            raise ValueError(f"Error : {winner.name} has too many chips ({winner.chips}) !")
        
        side_pots = self.handle_side_pots()
        
        # Handle side pots if multiple players go all-in
        side_pots = self.handle_side_pots()
        for i, pot in enumerate(side_pots):
            side_winner = self.determine_winner()
            print(f"The winner of side pot {i + 1} is: {side_winner.name}, with the hand: {side_winner.best_hand}")
            side_winner.chips += pot
            if side_winner.chips > self.total_chips:
                raise ValueError(f"Error: {side_winner.name} has too many chips ({side_winner.chips}) after winning a side pot!")

        self.remove_broke_players()
        self.change_dealer()
        
    def determine_winner(self):
        best_rank = -1
        winner = None
        
        for player in self.players :
            if not player.in_game:
                continue
            
            best_hand, rank = evaluate_hand(player.hand, self.public_cards)
            player.best_hand = best_hand
            player.rank = rank
            if rank > best_rank:
                best_rank = rank
                winner = player
            elif rank ==best_rank:
                comparison_result = compare_same_rank_hands(player.best_hand, winner.best_hand, rank)
                if comparison_result == 1:
                    winner = player
        return winner

    def handle_side_pots(self):
        # Creation of secondary pots to handle all-ins
        side_pots = []
        players_in_all_in = [player for player in self.players if player.in_game and player.current_bet > 0]
        players_in_all_in.sort(key=lambda x: x.current_bet)
        
        while players_in_all_in:
            min_bet = players_in_all_in[0].current_bet
            side_pot = sum(min_bet for player in players_in_all_in)
            side_pots.append(side_pot)
            for player in players_in_all_in:
                player.current_bet -= min_bet
                if player.current_bet ==0:
                    players_in_all_in.remove(player)
                    
        return side_pots
    
    def remove_broke_players(self) :
        for player in self.players :
            if player.chips <=0:
                print(f"{player.name} is eliminated from the game due to insufficient chips.")
     
        self.players = [player for player in self.players if player.chips >0]
        if len(self.players) <= 1:
            print("\n--- End of the game : only 1 player remaining")
        
    def simulate_games(self, num_games=10, visualize=True):
        results = {player.name: [] for player in self.players}
        self.total_chips = sum(player.chips for player in self.players)
        
        for game_number in range(num_games) :
            # Check the number of active players
            if len(self.players) <= 1:
                print("\n--- Simulation finished : one player remains ---")
                break
            
            if visualize:
                print(f"\n--- Game {game_number +1} ---")
                
            #Play a round
            self.play_round() 
            
            # Updating pots
            for player in self.players:
                results[player.name].append(player.chips)
                #if not player.in_game:
                    #results[player.name].append(0)
                
            for name in results.keys():
                if name not in [player.name for player in self.players]:
                    results[name].append(results[name][-1])
                    
            # Checking that the total chips is correct
            total_chips_in_game = sum(player.chips for player in self.players) + self.pot
            if total_chips_in_game != self.total_chips:
                print(f"Discrepancy detected: {total_chips_in_game} != {self.total_chips}")
                print(f"Pot: {self.pot}, Player chips: {[player.name + ': ' + str(player.chips) for player in self.players]}")
                raise ValueError(f"Incorrect chips: {total_chips_in_game} != {self.total_chips}")

            #  Eliminate a player if he does not have chips
            self.remove_broke_players()
            
            # Changing the dealers, blinds...
            self.change_dealer()
            
            # Resets pots and blinds
            self.pot=0
            self.public_cards=[]
            for player in self.players :
                player.hand = []
                player.current_bet = 0
                player.in_game = True # Everybody's back in the game
                
            # Create the deck if necessary
            self.deck = Deck()
            self.deck.shuffle()
            
        # Displaying final results
        # Vérification que toutes les listes dans 'results' ont la même longueur
        max_length = max(len(v) for v in results.values())
        for key in results:
            if len(results[key]) < max_length:
                last_value = results[key][-1] if results[key] else 0
                results[key].extend([last_value] * (max_length - len(results[key])))

        results_df = pd.DataFrame(results)
        if visualize:
            print("\n--- Simulation Results ---")
            print(results_df)

        return results_df
    
    def simulate_decision_monte_carlo(self, player, decision, num_simulations=100):
        """Simulates a decision with Monte Carlo and calculates expected gain."""
        print(f"[MC] Simulating decision '{decision}' for {player.name}...")
    
        # Step 1: Sace the initial state
        initial_state = {
            "players": [p.chips for p in self.players],
            "pot": self.pot,
            "public_cards": list(self.public_cards),
            "deck": list(self.deck.cards),
            "current_bets": [p.current_bet for p in self.players],
            "in_game_status": [p.in_game for p in self.players],
        }
        print("[MC] Initial state saved.")
    
        # vérification stricte de la cohérence
        total_chips_in_game = sum(initial_state["players"]) + initial_state["pot"]
        if total_chips_in_game != self.total_chips:
            print(f"[ERROR] Initial state discrepancy detected: {total_chips_in_game} != {self.total_chips}")
            raise ValueError(f"Incorrect initial state in Monte Carlo simulation.")
    
        print("[MC] Initial state saved and validated.")
        
        gains = []  # Liste des gains obtenus après chaque simulation
    
        for sim in range(num_simulations):
            print(f"[MC] Simulation {sim+1}/{num_simulations}")
            self.debug_state("Before simulation")
            
            # Étape 2 : Réinitialiser l'état pour chaque simulation
            self.pot = initial_state["pot"]
            self.public_cards = list(initial_state["public_cards"])
            self.deck.cards = list(initial_state["deck"])
    
            for idx, p in enumerate(self.players):
                p.chips = initial_state["players"][idx]
                p.current_bet = initial_state["current_bets"][idx]
                p.in_game = initial_state["in_game_status"][idx]
                
            # Validation après la réinitialisation
            total_chips_reset = sum(p.chips for p in self.players) + self.pot
            if total_chips_reset != self.total_chips:
                print(f"[ERROR] Reset state discrepancy detected during simulation {sim + 1}: {total_chips_reset} != {self.total_chips}")
                print(f"Pot: {self.pot}, Players: {[p.chips for p in self.players]}")
                raise ValueError("Discrepancy detected after resetting the state.")
    
            # Étape 3 : Appliquer la décision simulée
            
            if decision == "call":
                player.call(max(p.current_bet for p in self.players if p.in_game), self)
            elif decision == "raise":
                raise_amount = max(p.current_bet for p in self.players if p.in_game) + 10  # Exemple de raise fixe
                player.raise_bet(raise_amount, self)
            elif decision == "fold":
                player.fold()
            elif decision == "all-in":
                player.all_in(self)
            else:
                raise ValueError(f"Unknown decision: {decision}")
            
            self.debug_state(f"After simulation of decision '{decision}'")
            # Simulate random actions for other players without invoking full betting rounds
            #for opponent in [p for p in self.players if p != player and p.in_game]:
               # random_decision = rd.choice(["call", "fold", "all-in"])
                #if random_decision == "call":
                   # opponent.call(max(p.current_bet for p in self.players if p.in_game), self)
                #elif random_decision == "fold":
                    #opponent.fold()
                #elif random_decision == "all-in":
                    #opponent.all_in(self)
    
            # Validation après la décision
            total_chips_after_decision = sum(p.chips for p in self.players) + self.pot
            if total_chips_after_decision != self.total_chips:
                print(f"[ERROR] Discrepancy detected after decision '{decision}' during simulation {sim + 1}: {total_chips_after_decision} != {self.total_chips}")
                print(f"Pot: {self.pot}, Players: {[p.chips for p in self.players]}")
                raise ValueError("Discrepancy detected after applying the decision.")
            # Calculate gain/loss for the player
            player_gain = player.chips - initial_state["players"][self.players.index(player)]
            gains.append(player_gain)
           
    
        # Étape 5 : Restaurer l'état initial
        self.pot = initial_state["pot"]
        self.public_cards = list(initial_state["public_cards"])
        self.deck.cards = list(initial_state["deck"])
        for idx, p in enumerate(self.players):
            p.chips = initial_state["players"][idx]
            p.current_bet = initial_state["current_bets"][idx]
            p.in_game = initial_state["in_game_status"][idx]
    
        # Validation après la restauration de l'état
        total_chips_restored = sum(p.chips for p in self.players) + self.pot
        if total_chips_restored != self.total_chips:
            print(f"[ERROR] Discrepancy detected after restoring initial state: {total_chips_restored} != {self.total_chips}")
            print(f"Pot: {self.pot}, Players: {[p.chips for p in self.players]}")
            raise ValueError("Discrepancy detected after restoring the initial state.")
        
        # Calculer l'espérance de gain
        expected_gain = sum(gains) / num_simulations
        print(f"[MC] Expected gain for decision '{decision}' by {player.name}: {expected_gain}")
        return expected_gain

                
def card_value(card) : 
    values = {'2' : 2, '3' : 3, '4':4, '5':5, '6':6, '7':7, '8':8, '9':9, '10':10, 'J':11, 'Q':12, 'K':13, 'A':14}
    return values[card.rank]

def evaluate_hand(hand, public_cards):
    all_cards = hand+public_cards
    best_hand = None
    best_rank = -1
    
    # Generate all 5 cards combinations
    for combo in combinations(all_cards, 5): 
        rank = evaluate_combo(combo)
        if rank > best_rank : 
            best_rank = rank
            best_hand = combo
    return best_hand, best_rank

def evaluate_combo(combo) : 
    sorted_combo = sorted(combo, key = card_value, reverse = True)
    ranks = [card.rank for card in sorted_combo]
    suits = [card.suit for card in sorted_combo]
    rank_count = {rank: ranks.count(rank) for rank in set(ranks)}
    
    # FLush royale quinte
    if all(card.suit==sorted_combo[0].suit for card in sorted_combo) and ranks ==['A', 'K', 'Q', 'J', '10']:
        return 10

    # Straight flush
    if all(card.suit == sorted_combo[0].suit for card in sorted_combo) and (all(card_value(sorted_combo[i] - card_value(sorted_combo[i+1]) ==1)) for i in range(len(sorted_combo) - 1)):
        return 9
    
    #4 of a kind
    if 4 in rank_count.values():
        return 8
    
    # Full house
    if 3 in rank_count.values() and 2 in rank_count.values():
        return 7 #Full house
    
    # Flush verification (color)
    if all(card.suit == sorted_combo[0].suit for card in sorted_combo):
        return 6 
    
    # Straight combination 
    if all(card_value(sorted_combo[i]) - card_value(sorted_combo[i + 1]) == 1 for i in range(len(sorted_combo) - 1)):
        return 5 
    
    # Three of a kind
    if 3 in rank_count.values():
        return 4 #3 of a kind
    
    # 2 of a kind
    if list(rank_count.values()).count(2)==2:
        return 3 #2 of a kind
    
    # 2 of a kind
    if 2 in rank_count.values():
        return 2
    
    # Highest card
    return 1 

def compare_hands(hand1, hand2):
    hand1_sorted = sorted(hand1, key = card_value, reverse=True)
    hand2_sorted = sorted(hand2, key = card_value, reverse=True)
    
    for card1, card2 in zip(hand1_sorted, hand2_sorted):
        # Hand 1 wins
        if card_value(card1) > card_value(card2) : 
            return 1
        # Hand 2 wins
        elif card_value(card1) >card_value(card2):
            return -1
        else:
            return 0
    
def compare_same_rank_hands(hand1, hand2, hand_rank):
    if hand_rank in [2,3,4,7,8]: # 2 of a kinf, 2 pairs of 2 of a kind, 3 of a kind, full house, 4 of a kind
        ranks1 = [card.rank for card in hand1]
        ranks2 = [card.rank for card in hand2]
        
        # Frequency of each rank
        rank_count1 = {rank: ranks1.count(rank) for rank in set(ranks1)}
        rank_count2 = {rank: ranks2.count(rank) for rank in set(ranks2)}
        
        # Find the key cards and compare them
        key_card1 = max([card for card in hand1 if rank_count1[card.rank]>1], key=card_value)
        key_card2 = max([card for card in hand2 if rank_count2[card.rank]>1], key=card_value)
        
        if card_value(key_card1) > card_value(key_card2):
            return 1
        elif card_value(key_card1) < card_value(key_card2):
            return -1

    # Comparaison des kicker cards
    return compare_hands(hand1, hand2)
        
def visualize_poker_table(players, public_cards, pot, dealer_position, small_blind_pos, big_blind_pos, winner=None):
    fig, ax = plt.subplots(figsize=(8,8))
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-1.5, 1.5)
    ax.set_aspect('equal')
    ax.set_axis_off()
    
    # Drawing the poker table
    table = Ellipse((0,0), width=2, height=1, color="green", alpha=0.8)
    ax.add_patch(table)
    
    # Display public cards
    public_cards_text = " ".join([f"{card.rank}{suit_to_emoji(card.suit)}" for card in public_cards]) if public_cards else "None"
    ax.text(0, 0, f"Public Cards:\n{public_cards_text}", color="white", fontsize=12, ha="center", va="center", weight="bold")

    # Display players
    num_players = len(players)
    angles = np.linspace(0, 2 * np.pi, num_players, endpoint=False)
    
    for i, player in enumerate(players):
        angle = angles[i]
        x = 1.2*np.cos(angle) #x position
        y = 1.2*np.sin(angle) # y position
        
        # Display player's name
        ax.text(x, y+0.2, player.name, ha="center", color="black", fontsize=10, weight="bold")
        
        # Display player's cards
        if player.in_game :
            hand_text = "  ".join([f"{card.rank}{suit_to_emoji(card.suit)}" for card in player.hand])
        else :
            hand_text = "Folded ❌"
        ax.text(x, y, f"Cards: {hand_text}", ha="center", color="black", fontsize=9)
        
        # Display player's chips
        ax.text(x, y - 0.2, f"Chips: {player.chips}", ha="center", color="black", fontsize=9)

        # Display small / big blind chips
        if i == small_blind_pos:
            ax.text(x - 0.2, y - 0.3, "Small Blind 🟦", color="cyan", fontsize=10, weight="bold")
        if i == big_blind_pos:
            ax.text(x + 0.2, y - 0.3, "Big Blind 🟥", color="red", fontsize=10, weight="bold")
       
        # Display who the player is
        if i == dealer_position:
            ax.text(x - 0.2, y + 0.3, "Dealer 🔶", color="orange", fontsize=10, weight="bold")

    # Pot au centre
    ax.text(0, -0.3, f"Pot: {pot} chips", color="white", fontsize=14, ha="center", weight="bold")

    # Gagnant (après la dernière étape)
    if winner:
        ax.text(0, -0.6, f"Winner: {winner.name}", color="gold", fontsize=14, ha="center", weight="bold")

    # Affichage de la table
    plt.title("Poker Game Visualization", fontsize=16, pad=20, color="white")
    plt.show()
    
def suit_to_emoji(suit):
    suits = {
        "Hearts": "♥️",
        "Diamonds": "♦️",
        "Spades": "♠️",
        "Clubs": "♣️"
    }
    return suits.get(suit, suit)

def visualize_game(players, public_cards, pot) :
    fig, ax = plt.subplots(figsize=(8,6))
    ax.set_axis_off()
    
    table = Table(ax, bbox=[0, 0, 1, 1])
    
    nrows = len(players)+2 
    ncols = 4
    width, height = 1/ncols, 1/nrows
    
    headers = ["Player", "Cards", "Chips", "Current Bet"]
    for i, header in enumerate(headers):
        table.add_cell(0, i, width, height, text=header, loc="center", facecolor="lightgrey")

    # Rows for each player
    for row, player in enumerate(players, start=1):
        table.add_cell(row, 0, width, height, text=player.name, loc="center")
        table.add_cell(row, 1, width, height, text=" ".join(map(str, player.hand)) if player.hand else "Folded", loc="center")
        table.add_cell(row, 2, width, height, text=str(player.chips), loc="center")
        table.add_cell(row, 3, width, height, text=str(player.current_bet), loc="center")
        
    public_cards_text = " ".join(map(str, public_cards)) if public_cards else "None"
    table.add_cell(nrows - 1, 0, width * 2, height, text="Public Cards", loc="center", facecolor="lightblue")
    table.add_cell(nrows - 1, 2, width * 2, height, text=public_cards_text, loc="center", facecolor="lightblue")
    
    # Ligne pour le pot
    table.add_cell(nrows, 0, width * 2, height, text="Pot", loc="center", facecolor="lightgreen")
    table.add_cell(nrows, 2, width * 2, height, text=str(pot), loc="center", facecolor="lightgreen")

    ax.add_table(table)
    plt.title("Poker Game State")
    plt.show()
    
def MC_simulation(num_games=100, visualize=False) : 
    players = [
        Player('Troy', chips =1000, behavior='random'),
        Player('Sacha', chips=1000, behavior='aggressive'),
        Player('Max', chips=1000, behavior='passive'),
        Player('MC', chips=1000, behavior='montecarlo')
        ]
    
    game = PokerGame(players)
    results_df = game.simulate_games(num_games=num_games, visualize=visualize)
    analyze_results(results_df)
    
def analyze_results(results_df):
    print("\n--- Statistical Analysis ---")
    print(results_df.describe())
    
    #Histogram of chips per players
    for player in results_df.columns:
        plt.hist(results_df[player], bins=20, alpha=0.7, label=player, edgecolor='black')
    plt.title("Player's gains distribution")
    plt.xlabel("Gains")
    plt.ylabel("Frequency")
    plt.legend()
    plt.show()
    
    # Curve of gains
    results_df.plot(figsize=(10, 6))
    plt.title("Evolution of the current gains")
    plt.xlabel("Game n°")
    plt.ylabel("Chips")
    plt.legend(title="Players")
    plt.grid()
    plt.show()
    
if __name__ == "__main__":
    MC_simulation(num_games=10, visualize=True)
#game.play_round()

# Launching of several games
#num_games = 10
#results = game.simulate_games(num_games)
#print("\n--- Final Results After Simu ---")
#for players, chips in results.items():
    #print(f"{players} : {chips} chips")
        
