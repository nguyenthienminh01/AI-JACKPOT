import logging
import random
import collections
import os
from typing import List, Dict, Any
from .base_agent import BaseAgent

class LLMAgent(BaseAgent):
    """
    Generic AI Agent that uses an LLM (via OpenAI/Groq API) to execute various strategies.
    """
    def __init__(self, name: str, config: Dict[str, Any], agent_config: Dict[str, Any], game_config: Dict[str, Any] = None):
        super().__init__(name, config, game_config)
        self.agent_config = agent_config
        self.api_key = agent_config.get('api_key')
        self.base_url = agent_config.get('base_url')
        self.model = agent_config.get('model')
        self.client = None
        self._init_client()

    def _init_client(self):
        if not self.api_key:
            self.logger.warning(f"No API key found for agent {self.name}. AI features disabled.")
            return

        provider = self.agent_config.get('provider', 'OpenAI')
        
        if provider == 'Google':
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.client = genai
                self.provider = 'Google'
            except ImportError as e:
                self.logger.error(f"google-generativeai library not installed. Error: {e}")
        else:
            # Default to OpenAI/Groq
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
                self.provider = 'OpenAI'
            except ImportError:
                self.logger.error("OpenAI library not installed.")

    def predict(self, strategy: str, rounds: int = 5) -> List[Dict[str, Any]]:
        """
        Executes a specific strategy using the LLM.
        """
        if not self.client:
            return self._fallback_prediction(rounds, "Missing API Key/Client")

        prompt = self._construct_prompt(strategy)
        if not prompt:
            return self._fallback_prediction(rounds, f"Unknown Strategy: {strategy}")

        predictions = []
        for i in range(rounds):
            try:
                content = ""
                if self.provider == 'Google':
                    model = self.client.GenerativeModel(self.model)
                    response = model.generate_content(prompt)
                    content = response.text.strip()
                else:
                    # OpenAI/Groq
                    temp = 1.0 if self.model == 'gpt-5-mini' else 0.7
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=temp
                    )
                    content = response.choices[0].message.content.strip()
                
                nums, reasoning = self._parse_output(content)
                
                predictions.append({
                    "round": i + 1,
                    "numbers": nums,
                    "reasoning": f"[{strategy}] {reasoning}"
                })
            except Exception as e:
                self.logger.error(f"Error during LLM prediction for strategy {strategy}: {e}")
                predictions.append(self._fallback_prediction(1, f"LLM Error: {e}")[0])
        return predictions

    def _construct_prompt(self, strategy: str) -> str:
        # Limit history to avoid token overflow
        # Max3DPro has 330 columns per row, so even 20 rows = massive tokens
        recent_history = self.history.head(5) if not self.history.empty else self.history
        
        # For games with many columns (like Max3DPro), only show first 30 columns
        if not recent_history.empty and len(recent_history.columns) > 30:
            display_cols = list(recent_history.columns[:30])
            recent_history = recent_history[display_cols]
        
        base_prompt = f"""
        Bạn là một chuyên gia xổ số.
        Bạn cần dự đoán 6 số từ 1 đến {self.max_number}.
        Dữ liệu lịch sử (5 kỳ gần nhất, mẫu đại diện):
        {recent_history.to_string() if not recent_history.empty else "Không có dữ liệu lịch sử."}
        Thống kê tần suất:
        {self._get_frequency_stats()}
        
        YÊU CẦU QUAN TRỌNG VỀ ĐỊNH DẠNG:
        Hãy trả về kết quả theo đúng định dạng sau (không thêm bất kỳ lời dẫn nào khác):
        n1, n2, n3, n4, n5, n6 | Lý do chi tiết bằng tiếng Việt
        
        Ví dụ:
        01, 05, 10, 15, 20, 25 | Dựa trên phân tích tần suất...
        """
        
        if strategy == "MonteCarlo":
            return base_prompt + """
            Chiến lược: Mô phỏng Monte Carlo.
            Sử dụng phương pháp lấy mẫu ngẫu nhiên có tính toán để chọn số.
            Đảm bảo tính ngẫu nhiên và tránh các mẫu quá rõ ràng.
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "Frequency":
            return base_prompt + """
            Chiến lược: Phân tích Tần suất (Nóng/Lạnh).
            Kết hợp các số nóng (xuất hiện nhiều) và số lạnh (xuất hiện ít) để cân bằng xác suất.
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "Random":
            return base_prompt + """
            Chiến lược: Chọn 6 số ngẫu nhiên.
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "HotNumbers":
            return base_prompt + """
            Chiến lược: Chọn 6 số "nóng" nhất (xuất hiện nhiều nhất trong lịch sử).
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "ColdNumbers":
            return base_prompt + """
            Chiến lược: Chọn 6 số "lạnh" nhất (xuất hiện ít nhất trong lịch sử).
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "Balanced":
            return base_prompt + """
            Chiến lược: Chọn 6 số cân bằng, không quá nóng cũng không quá lạnh, phân bổ đều.
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "HistoricalPattern":
            return base_prompt + """
            Chiến lược: Phân tích các mẫu số trong dữ liệu lịch sử.
            Áp dụng phân tích này vào dữ liệu lịch sử.
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "RAG":
            rag_context = self._get_rag_context()
            return base_prompt + f"""
            Chiến lược: RAG (Retrieval-Augmented Generation).
            Kiến thức tham khảo:
            {rag_context}
            
            Hãy áp dụng kiến thức trên để đưa ra dự đoán.
            QUAN TRỌNG: Trong phần "reasoning", hãy trích dẫn nguồn sách/tài liệu bạn đã sử dụng (ví dụ: "Theo sách [Tên sách]...").
            Dự đoán 6 số không tuần tự.
            """
        elif strategy == "AdvancedAnalysis":
            return base_prompt + """
            Strategy: Advanced statistical analysis.
            Analyze the historical data for trends, deviations, and potential biases.
            Apply this advice to the historical data.
            Predict 6 unique numbers.
            IMPORTANT: Do NOT predict 1, 2, 3, 4, 5, 6. Use the analysis to find scattered numbers.
            Output format: "n1, n2, n3, n4, n5, n6 | Reasoning"
            """
            
        return ""

    def _parse_output(self, content: str):
        import re
        if "|" in content:
            nums_str, reasoning = content.split("|", 1)
        else:
            nums_str = content
            reasoning = "AI Prediction"
        
        nums = [int(n) for n in re.findall(r'\d+', nums_str)]
        nums = [n for n in nums if 1 <= n <= self.max_number]
        nums = list(set(nums))
        
        self.logger.info(f"Parsed numbers: {nums} from content: {content[:50]}...")

        # Validation: Reject suspicious sequences or lazy predictions
        # Check if it contains 5 or more numbers from 1-6
        if len(set(nums).intersection({1, 2, 3, 4, 5, 6})) >= 5:
            self.logger.warning(f"Detected lazy prediction {nums}. Falling back to random.")
            nums = [] # Force fallback fill
        
        # Check if numbers are sequential (e.g. 10, 11, 12, 13, 14, 15)
        if len(nums) >= 6:
            sorted_n = sorted(nums[:6])
            is_sequential = True
            for k in range(len(sorted_n) - 1):
                if sorted_n[k+1] != sorted_n[k] + 1:
                    is_sequential = False
                    break
            if is_sequential:
                self.logger.warning(f"Detected sequential prediction {nums}. Falling back to random.")
                nums = []

        # Fill if missing
        while len(nums) < 6:
            new_n = random.randint(1, self.max_number)
            if new_n not in nums:
                nums.append(new_n)
        
        return sorted(nums[:6]), reasoning.strip()

    def _fallback_prediction(self, rounds, reason):
        preds = []
        for i in range(rounds):
            nums = sorted(random.sample(range(1, self.max_number + 1), 6))
            preds.append({
                "round": i+1,
                "numbers": nums,
                "reasoning": f"Fallback: {reason}"
            })
        return preds

    def _get_frequency_stats(self):
        if self.history.empty:
            return {"hot": [], "cold": []}
        all_nums = []
        for col in ['n1', 'n2', 'n3', 'n4', 'n5', 'n6']:
            if col in self.history.columns:
                all_nums.extend(self.history[col].tolist())
        counter = collections.Counter(all_nums)
        most_common = counter.most_common()
        return {
            "hot": [n for n, c in most_common[:10]],
            "cold": [n for n, c in most_common[-10:]]
        }

    def _get_rag_context(self):
        # Try to use the RAG logic if available
        try:
            # Lazy import to avoid circular dependencies or startup errors
            import sys
            sys.path.append(os.getcwd())
            from rag_predict import LotteryPredictor
            
            # Initialize predictor
            if not hasattr(self, 'rag_predictor'):
                self.rag_predictor = LotteryPredictor()
            
            # Query for relevant knowledge
            query = "probability statistics lottery prediction algorithms hot cold numbers"
            chunks = self.rag_predictor.retrieve_knowledge(query)
            
            if not chunks or (len(chunks) == 1 and chunks[0].get('source') == 'System'):
                return "RAG Knowledge Base not available. Using general probability principles."
            
            # Format context with sources
            context_parts = []
            for i, chunk in enumerate(chunks):
                source = chunk.get('source', 'Unknown')
                # Remove extension for cleaner display
                if '.' in source:
                    source = source.rsplit('.', 1)[0]
                
                content = chunk.get('content', '').strip()
                context_parts.append(f"[{i+1}] (Source: {source}): {content}")
                
            return "\n\n".join(context_parts)
        except Exception as e:
            self.logger.warning(f"Failed to retrieve RAG context: {e}")
            return "Balance high and low numbers (Fallback)."
