import random as rd
from itertools import combinations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.table import Table
from matplotlib.patches import Ellipse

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
        self.prior_prob_win = 0.5
        self.evidence = []
        self.likelihoods = {'raise':0.7, 'call':0.5, 'fold':0.3}
        self.beliefs = {'aggressive':0.3, 'passive':0.3, 'random':0.4} #Believes a priori
        
    def update_beliefs(self, action) : 
        likelihoods = {
            'aggressive': {'raise': 0.6, 'call': 0.3, 'fold': 0.1},
            'passive': {'raise': 0.2, 'call': 0.7, 'fold': 0.1},
            'random': {'raise': 0.4, 'call': 0.4, 'fold': 0.2},}

        posterior = {}
        for behavior in self.beliefs:
            posterior[behavior] = self.beliefs[behavior] * likelihoods[behavior].get(action, 0.1)
        total = sum(posterior.values())
        self.beliefs = {k: v / total for k, v in posterior.items()} if total > 0 else self.beliefs
        
    def update_bayes_prob(self, action, public_cards, deck, game):
        
        #likelihood = self.likelihoods.get(action, 0.5)
        #prior = self.prior_prob_win
        
        #posterior = (likelihood*prior) / (likelihood*prior + (1-likelihood)*(1-prior))
        #self.prior_prob_win = posterior
        
        #Calculating conditional probability for the cards
        likelihood_cards_win = game.calculate_card_probability(self, public_cards, deck, win=True)
        likelihood_cards_lose = game.calculate_card_probability(self, public_cards, deck, win=False)
    
        #Updating the bayesian probabilities with the actions and the cards
        likelihood = self.likelihoods.get(action, 0.5)
        prior = self.prior_prob_win
        posterior = (
            (likelihood * likelihood_cards_win * prior) /
            ((likelihood * likelihood_cards_win * prior) + ((1 - likelihood) * likelihood_cards_lose * (1 - prior)))
        )
    
        self.prior_prob_win = posterior
        
    def calculate_exp_value(self, current_pot, current_bet, prob_win):
        ev_call = prob_win * (current_pot + current_bet) - (1 - prob_win) * current_bet
        ev_fold = 0  # Pas de perte/gain en foldant
        ev_raise = prob_win * (current_pot + 2 * current_bet) - (1 - prob_win) * 2 * current_bet
        return {'call': ev_call, 'fold': ev_fold, 'raise': ev_raise}
    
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
        
        # Calculate Bayesian probability P(win | action, cards)
        bayesian_prob = game.calculate_bayesian_win_probability(
            self, action=None,  # Action can be passed in specific scenarios
            public_cards=game.public_cards,
            deck=game.deck
            )
        #prob_win = game.hand_probability(self, game.public_cards, game.deck)
        
        log_entry = {"player": self.name,
                    "chips": self.chips,
                    "current_bet": self.current_bet,
                    "bayesian_prob": bayesian_prob,
                    "decision": None,  # Définie plus tard
                    }
        
        #Agressive behavior
        if self.behavior == 'aggressive':
            #prob_win = game.hand_probability(self, game.public_cards, game.deck)
            if current_bet == 0 or bayesian_prob > 0.6:
                decision = 'raise'
            elif bayesian_prob >0.2:
                decision = 'call'
            else:
                decision = 'fold'

        #Passive behavior
        elif self.behavior == 'passive':
            #prob_win = game.hand_probability(self, game.public_cards, game.deck)
            if current_bet == 0 or rd.random() > 0.8:
                decision = 'call'
            else:
                decision = 'fold'
        
        #Random behavior
        elif self.behavior == 'random':
            # Adjusting probabilities depending on available information
            #prob_win = game.hand_probability(self, game.public_cards, game.deck)
            weighted_choices = [('call', bayesian_prob), ('raise', 1 - bayesian_prob), ('fold', 0.2)]
            decision = rd.choices(
                [choice[0] for choice in weighted_choices],
                weights=[choice[1] for choice in weighted_choices],
                k=1
            )[0]
            #decision = rd.choice(['call', 'raise', 'fold'])
                
        elif self.behavior == 'optimal':
            decision = self.optimize_decision(bayesian_prob, current_bet, self.chips, game.pot)

        #APPLYING DECISION                      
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
            
         # Updating log
        log_entry["decision"] = decision
        game.decision_log.append(log_entry)        
        return decision
    
    def call(self, current_bet, game):
        #amount = current_bet - self.current_bet
        amount_to_call = current_bet - self.current_bet
        print(f"[DEBUG] {self.name} attempting to call. Current bet: {self.current_bet}, Target bet: {current_bet}, Amount to call: {amount_to_call}, Chips: {self.chips}")

        if amount_to_call <= 0:
            print(f"[DEBUG] {self.name} calls with 0. No chips deducted.")
            return  #Nothing to add to the pot if amount to call is negative 
        
        if amount_to_call <= self.chips:
            self.chips -= amount_to_call
            self.current_bet += amount_to_call
            game.update_pot(amount_to_call)
            print(f"[DEBUG] {self.name} calls successfully. Remaining chips: {self.chips}, New current bet: {self.current_bet}")
        else:
            print(f"[DEBUG] {self.name} does not have enough chips to call. Going all-in.")
            self.all_in(game)
            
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
        #Current bets stay in pot
        #self.current_bet = 0
        
    def all_in(self, game):
        """Player goes all-in."""
        all_in_amount = self.chips
        print(f"[DEBUG] {self.name} goes all-in with {all_in_amount} chips.")
    
        game.update_pot(all_in_amount)  # Adds it all to pot with PokerGame
        print(f"{self.name} goes all-in with {self.chips}.")
        self.current_bet += self.chips
        self.chips = 0
        
    def optimize_decision(self, prob_win, current_bet, chips, pot):
        prob_win = self.prior_prob_win
        
        # Expected values calculation
        expected_value_call = prob_win * (pot + current_bet) - (1 - prob_win) * current_bet
        expected_value_raise = prob_win * (pot + 2 * current_bet) - (1 - prob_win) * (2 * current_bet)
        expected_value_fold = 0  # Pas de coût, ni de gain
    
        # Determine best action depending on EV
        decisions = {
            "call": expected_value_call,
            "raise": expected_value_raise,
            "fold": expected_value_fold
        }
        return max(decisions, key=decisions.get)
    
    def reset_prior(self):
        self.prior_prob_win = 0.5

        
class PokerGame :
    def __init__(self, players):
        self.players = players
        self.deck = Deck()
        self.deck.shuffle()
        self.public_cards = []
        self.pot =0
        self.dealer_position = 0 #Dealer position changes each round
        self.total_chips = sum(player.chips for player in players) #Total fixed chips
        self.decision_log = []
        
    def calculate_card_probability(self, player, public_cards, deck, win=True):
        #Calculates prob of cards given a state        
        favorable_outcomes = 0
        total_outcomes = 0
    
        #Simulatig all remaining cards in deck
        for card in deck.cards:
            potential_cards = public_cards + player.hand + [card]
            for combo in combinations(potential_cards, 5):
                rank = evaluate_combo(combo)
                if win and rank >= 6:  # Flush or best hand to win
                    favorable_outcomes += 1
                elif not win and rank < 6:  # Weak hand to lose
                    favorable_outcomes += 1
                total_outcomes += 1
    
        return favorable_outcomes / total_outcomes if total_outcomes > 0 else 0.5
    
    def calculate_action_likelihood(self, player, action, win):
        # Calculates conditional prob of a given action depending on status (win or lose) of a player
        # Conditional probas based on behavior
        likelihoods = {
            'aggressive': {
                True: {'raise': 0.8, 'call': 0.15, 'fold': 0.05},  # If player wins
                False: {'raise': 0.6, 'call': 0.3, 'fold': 0.1}    # If player loses
            },
            'passive': {
                True: {'raise': 0.2, 'call': 0.7, 'fold': 0.1},
                False: {'raise': 0.1, 'call': 0.5, 'fold': 0.4}
            },
            'random': {
                True: {'raise': 0.4, 'call': 0.4, 'fold': 0.2},
                False: {'raise': 0.3, 'call': 0.4, 'fold': 0.3}
            },
            'optimal': {
                True: {'raise': 0.6, 'call': 0.3, 'fold': 0.1},
                False: {'raise': 0.4, 'call': 0.4, 'fold': 0.2}
            }
        }
    
        
        behavior = player.behavior
    
        return likelihoods.get(behavior, {}).get(win, {}).get(action, 0.1)  # 0.1 par défaut si non défini

    def calculate_bayesian_win_probability(self, player, action, public_cards, deck):
        #Combines P(action | win) and P(cards | win) to estimate P(win | action, cards).
        
        # P(action | win) and P(action | lose)
        likelihood_action_win = self.calculate_action_likelihood(player, action, win=True)
        likelihood_action_lose = self.calculate_action_likelihood(player, action, win=False)
    
        # P(cards | win) and P(cards | lose)
        likelihood_cards_win = self.calculate_card_probability(player, public_cards, deck, win=True)
        likelihood_cards_lose = self.calculate_card_probability(player, public_cards, deck, win=False)
    
        # Prior P(win) and P(lose)
        prior_win = player.prior_prob_win
        prior_lose = 1 - prior_win
    
        # Numerator : P(action, cards | win) * P(win)
        numerator = likelihood_action_win * likelihood_cards_win * prior_win
    
        # Denominator : P(action, cards)
        denominator = (
            (likelihood_action_win * likelihood_cards_win * prior_win) +
            (likelihood_action_lose * likelihood_cards_lose * prior_lose)
        )
    
        # Posterior : P(win | action, cards)
        posterior = numerator / denominator if denominator > 0 else 0.5
    
        # Update player's probability
        player.prior_prob_win = posterior
        return posterior


    def hand_probability(self, player, public_cards, deck):
        # Evalueates prob that player improves its hand 
        total_outcomes = 0
        favorable_outcomes = 0

        #Simulate all remaining cards in deck
        for card in deck.cards:
            potential_cards = public_cards + player.hand + [card]
            for combo in combinations(potential_cards, 5):
                rank = evaluate_combo(combo)
                if rank >= 6:  # Flush or best hand
                    favorable_outcomes += 1
                total_outcomes += 1

        return favorable_outcomes / total_outcomes if total_outcomes > 0 else 0
    
    def update_beliefs_after_round(self, winner):
        for player in self.players:
            if player != winner:
                action = 'fold' if not player.in_game else 'call'
                player.update_beliefs(action)
    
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

        current_bet = max(player.current_bet for player in self.players if player.in_game)
        betting_order = self.players[starting_position:] + self.players[:starting_position]
    
        for player in betting_order:
            if not player.in_game:
                print(f"[DEBUG] {player.name} is out of the game.")
                continue
            
            print(f"[DEBUG] {player.name}'s turn. Current chips: {player.chips}, Current bet: {player.current_bet}, Current pot: {self.pot}")
            previous_bet = player.current_bet
            
            decision = player.make_decision(current_bet, self)
            print(f"[DEBUG] {player.name} decision: {decision}")
            
            
            for other_player in self.players:
                if other_player != player and other_player.in_game:
                    other_player.update_bayes_prob(decision, self.public_cards, self.deck, self)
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
            
            
            # Checking incoherences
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
        if amount <= 0:
            print(f"[DEBUG] Invalid pot update: {amount}. No changes made. Current pot: {self.pot}")
            return
        
        print(f"[DEBUG] Updating pot. Initial pot: {self.pot}, Amount to add: {amount}")
        self.pot += amount
        total_chips_in_game = sum(player.chips for player in self.players) + self.pot
        print(f"[DEBUG] Pot updated: {self.pot}. Total chips in game after update: {total_chips_in_game}")

        
        if total_chips_in_game != self.total_chips:
            print(f"[ERROR] Discrepancy detected after pot update: {total_chips_in_game} != {self.total_chips}")
            print(f"[DEBUG] Players' chips: {[f'{p.name}: {p.chips}' for p in self.players]}, Pot: {self.pot}")
            raise ValueError(f"Pot discrepancy detected: {total_chips_in_game} != {self.total_chips}")

    def play_round(self):
        self.reset_deck()
        small_blind_pos, big_blind_pos = self.set_blinds()
        visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        for player in self.players:
            player.reset_prior()
            
        self.deal_private_cards()
        #visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        # 1st betting round before cards dealt
        if self.play_betting_round(starting_position=(self.dealer_position +3) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            return
        print("Game after the 1st dealing round")
        
        # Flop (3 public cards)
        self.deal_flop()
        #visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
        print("Game after the flop round")
        
        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
            return
        
        # Turn ( +1 public card)
        self.deal_turn()
        #visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

        if self.play_betting_round(starting_position=(self.dealer_position + 1) % len(self.players)) == 'winner_declared':
            self.remove_broke_players()
            visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)
            return
        print("Game after the turn round")
        
        # River ( +1 public card, FINAL)
        self.deal_river()
        #visualize_poker_table(self.players, self.public_cards, self.pot, self.dealer_position, small_blind_pos, big_blind_pos)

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
        
        for player in self.players:
            player.reset_prior()
            
        self.pot = 0
        
        # Checking of total chips after dealing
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
        for player in self.players:
            player.reset_prior()
            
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
        # Checking that all lists in 'results' have same length
        max_length = max(len(v) for v in results.values())
        for key in results:
            if len(results[key]) < max_length:
                last_value = results[key][-1] if results[key] else 0
                results[key].extend([last_value] * (max_length - len(results[key])))

        results_df = pd.DataFrame(results)
        if visualize:
            print("\n--- Simulation Results ---")
            #print(results_df)
            visualize_probabilities(self)
            #visualize_player_gains(results_df)
            self.save_game_log("poker_game_log.csv")
            visualize_combined_probabilities(self)
            
        return results_df
    
    def save_game_log(self, filename="poker_game_log.csv"):
        import csv
        with open(filename, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=self.decision_log[0].keys())
            writer.writeheader()
            writer.writerows(self.decision_log)
        print(f"Game log saved to {filename}")
                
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

    # Comparison of kicker cards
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

def visualize_combined_probabilities(self):
    prob_data = [log["bayesian_prob"] for log in self.decision_log]
    player_names = [log["player"] for log in self.decision_log]

    plt.figure(figsize=(10, 6))
    plt.bar(player_names, prob_data, color='green', alpha=0.6)
    plt.title("Probabilités combinées de victoire par joueur")
    plt.ylabel("Probabilité")
    plt.xlabel("Joueurs")
    plt.xticks(rotation=45)
    plt.show()
    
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
    
def MC_simulation(num_games=100, visualize=True) : 
    players = [
        Player('Mario', chips =1000, behavior='random'),
        Player('Luigi', chips=1000, behavior='aggressive'),
        Player('Bowser', chips=1000, behavior='passive'),
        Player('Peach', chips=1000, behavior='optimal'),
        ]
    
    game = PokerGame(players)
    results_df = game.simulate_games(num_games=num_games, visualize=visualize)
    analyze_results(results_df)
    for log in game.decision_log:
        print(log)
    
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
    
def visualize_player_gains(results_df):
    results_df.plot(figsize=(10, 6))
    plt.title("Evolution of players' gains")
    plt.xlabel("Game n°")
    plt.ylabel("Chips")
    plt.legend(title="Players")
    plt.grid()
    plt.show()

def visualize_probabilities(game):
    prob_data = [log["bayesian_prob"] for log in game.decision_log]
    player_names = [log["player"] for log in game.decision_log]

    plt.figure(figsize=(12, 6))
    plt.bar(player_names, prob_data, color='blue', alpha=0.6)
    plt.title("Estimated probabilities of victory per player")
    plt.ylabel("ProbabilitY")
    plt.xlabel("Players")
    plt.xticks(rotation=45)
    
    for i, v in enumerate(prob_data):
        plt.text(i, v+0.01, f"{v:.2f}", ha='center', va='bottom', fontsize=10)
        
    plt.legend(["Estimated probability"], loc="upper right")
    plt.show()

    
if __name__ == "__main__":
    MC_simulation(num_games=100, visualize=True)
#game.play_round()

# Launching of several games
#num_games = 10
#results = game.simulate_games(num_games)
#print("\n--- Final Results After Simu ---")
#for players, chips in results.items():
    #print(f"{players} : {chips} chips")
        