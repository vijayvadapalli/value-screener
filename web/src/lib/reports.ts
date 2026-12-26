// Every report the site has, in the order the home page and the navigation show them. One place to add a report.

export interface Report {
	href: string; // the app's route
	data: string; // its file in data/
	title: string;
	short: string; // in the navigation bar
	about: string; // one line on the home page
}

export interface Section {
	title: string;
	short: string;
	reports: Report[];
}

export const SECTIONS: Section[] = [
	{
		title: 'Full valuations',
		short: 'Lists',
		reports: [
			{ href: '/core', data: 'lists/core.json', title: 'Core', short: 'Core',
				about: "Miners, royalties and uranium from the Valuation Playbook, valued at today's metal prices" },
			{ href: '/tech', data: 'lists/tech.json', title: 'Big tech, chips & energy', short: 'Tech',
				about: 'Apple to ASML, plus a few energy names – value vs price and a growth screen with backtest' },
			{ href: '/oil', data: 'lists/oil.json', title: 'Oil & gas', short: 'Oil',
				about: 'Majors, producers, services and royalties, valued from their latest results' },
			{ href: '/miners', data: 'lists/miners.json', title: 'Miners', short: 'Miners',
				about: 'Full valuations of the miners promoted from the screen' },
			{ href: '/watchlist', data: 'lists/watchlist.json', title: 'Metals watchlist', short: 'Watchlist',
				about: 'Gold, silver and uranium names worth watching for a buy level' }
		]
	},
	{
		title: 'Screens',
		short: 'Screens',
		reports: [
			{ href: '/us-screen', data: 'us-screen.json', title: 'S&P 500 + Nasdaq-100', short: 'US',
				about: 'About 520 US large caps from their own SEC filings, plus a growth screen and backtest' },
			{ href: '/miners-screen', data: 'miners-screen.json', title: 'Miners screen', short: 'Miners',
				about: 'About 270 miners from seven mining ETFs – a quick first pass' }
		]
	},
	{
		title: 'India',
		short: 'India',
		reports: [
			{ href: '/nifty50', data: 'lists/nifty50.json', title: 'Nifty 50', short: 'Nifty 50',
				about: 'Growth screen, value vs price and growth priced in' },
			{ href: '/midcap150', data: 'lists/midcap150.json', title: 'Nifty Midcap 150', short: 'Midcap 150',
				about: 'Growth screen of the midcaps, with company pages' }
		]
	},
	{
		title: 'Model portfolios',
		short: 'Portfolios',
		reports: [
			{ href: '/model/balanced', data: 'model/balanced.json', title: 'Balanced', short: 'Balanced',
				about: 'US quality value, miners, energy, uranium and a defensive sleeve – at most 15 names' },
			{ href: '/model/resources', data: 'model/resources.json', title: 'Resources, value first', short: 'Resources',
				about: 'Miners and royalties first, then energy and uranium – scored mostly on value' }
		]
	}
];
