# Getting Started

## Prerequisites

- Python 3.11 or higher
- Node.js 18 or higher
- A Kraken exchange account with API access
- An Anthropic API key (for AI reasoning features)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-org/tradingbot.git
cd tradingbot
```

### 2. Backend setup

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt
```

### 3. Frontend setup

```bash
cd frontend
npm install
```

## Configuration

Create a `.env` file in the project root by copying the example:

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

```env
KRAKEN_API_KEY=your_kraken_api_key
KRAKEN_API_SECRET=your_kraken_api_secret
ANTHROPIC_API_KEY=your_anthropic_api_key
DATABASE_URL=sqlite:///./tradingbot.db
```

You can also set these values later through the Settings page in the dashboard.

## Running the Application

### Start the backend

From the project root:

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

### Start the frontend

In a separate terminal, from the `frontend/` directory:

```bash
npm run dev
```

The dashboard will be available at `http://localhost:5173`.

## First Run

1. Open your browser and navigate to `http://localhost:5173`.
2. You will see the Dashboard page with empty data panels.
3. Go to **Settings** in the left sidebar and enter your Kraken and Anthropic API keys.
4. Click **Test Connection** to verify your credentials.
5. Save the settings.
6. Go to **Bots** to create your first trading bot.
7. Once a bot is created, start it from the Bots page or the sidebar.

## Paper Trading

By default, new bots are created in paper trading mode. This means trades are simulated without real money. It is strongly recommended to run your bot in paper trading mode for at least a few days before enabling live trading.
