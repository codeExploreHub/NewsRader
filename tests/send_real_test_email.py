"""
Send a real test email using QQ Mail.

This script will actually send an email to verify your configuration works.
Make sure you have configured EMAIL_AUTH_CODE in your .env file first!

Usage:
    python tests/send_real_test_email.py
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
from datetime import datetime, timezone
from dotenv import load_dotenv

from src.services.email_notifier import EmailNotifier
from src.models import ContentItem, SourceType


async def send_real_test_email():
    """Send a real test email to verify QQ Mail configuration."""
    
    # Load environment variables
    load_dotenv()
    
    print("=" * 60)
    print("Real Email Test - QQ Mail")
    print("=" * 60)
    
    # Configure email notifier for QQ Mail
    config = {
        'smtp_server': 'smtp.qq.com',
        'smtp_port': 465,
        'sender_email': os.getenv('SEND_EMAIL_ACCOUNT'),
        'auth_code_env': 'EMAIL_AUTH_CODE',
        'sender_name': 'NewsRader Bot',
        'recipients': [os.getenv('EMAIL_USERNAME')],
        'use_ssl': True
    }
    
    print(f"\n📧 From: {config['sender_email']}")
    print(f"📧 To: {', '.join(config['recipients'])}")
    print(f"🔐 SMTP: {config['smtp_server']}:{config['smtp_port']} (SSL)")
    
    # Create sample news items based on real briefing
    sample_items = [
        ContentItem(
            id="test:reddit:1",
            source_type=SourceType.REDDIT,
            title="Study reveals the most common types of marine litter worldwide: food and beverage related plastics dominate shoreline debris globally",
            url="https://www.reddit.com/r/science/comments/1tmaljm/study_reveals_the_most_common_types_of_marine/",
            author="sr_local",
            published_at=datetime.now(timezone.utc),
            score=10.0,
            comments=23,
            ai_score=10.0,
            ai_tags=["marine-litter", "plastic-pollution", "environmental-science"],
            content="Study reveals the most common types of marine litter worldwide: food and beverage related plastics dominate shoreline debris globally",
            detailed_summary_en="A new study reveals that food and beverage related plastics are the most common types of marine debris on shorelines worldwide. Specifically, plastic food packaging, caps/lids, and plastic bottles rank among the top three most abundant types. This discovery is significant as it highlights the severe threat of plastic pollution to marine environments, particularly items closely linked to daily consumption. It provides a scientific basis for developing more effective marine debris management policies and raises public awareness about the environmental impact of consumption behavior.",
            detailed_summary_zh="一项最新研究发现，食品和饮料相关的塑料制品是全球海岸线上最常见的海洋垃圾类型。具体而言，塑料食品包装、瓶盖/盖子和塑料瓶位列最常见垃圾类型前三名。这一发现具有重要意义，因为它突显了塑料污染对海洋环境的严重威胁，尤其是与日常消费密切相关的物品。它为制定更有效的海洋垃圾管理政策提供了科学依据，并提高了公众对消费行为对环境影响的关注。",
            what_is_new_en="A new study reveals that food and beverage related plastics are the most common marine debris on shorelines worldwide, with plastic food packaging, caps/lids, and plastic bottles ranking in the top three.",
            what_is_new_zh="一项最新研究揭示，全球海岸线上最常见的海洋垃圾是食品和饮料相关的塑料制品，其中塑料食品包装、瓶盖/盖子以及塑料瓶位列最常见垃圾类型前三名。",
            why_it_matters_en="The study highlights the severe threat of plastic pollution to marine environments, especially plastics linked to daily consumption, providing a scientific basis for more effective marine debris governance policies and raising public awareness about the environmental impact of daily consumption behavior.",
            why_it_matters_zh="该研究凸显了塑料污染对海洋环境的严重威胁，尤其是与日常消费密切相关的塑料垃圾，为制定更有效的海洋垃圾治理政策提供了科学依据，也提醒公众关注日常消费行为对环境的影响。",
            key_details_en="The study shows that plastic food packaging, plastic caps/lids, and plastic bottles are the three most abundant types of debris on global shorelines, all belonging to food and beverage related plastics. These plastics are not only abundant but also difficult to degrade, posing long-term threats to marine ecosystems.",
            key_details_zh="研究显示，塑料食品包装、塑料瓶盖/盖子和塑料瓶是全球海岸线垃圾中数量最多的三种类型，均属于食品和饮料相关塑料制品。这些塑料垃圾不仅数量庞大，而且难以降解，对海洋生态系统构成长期威胁。",
            background_en="Marine debris pollution is a global environmental problem, with plastics accounting for the highest proportion and greatest harm. These debris mainly originate from land activities, entering oceans through rivers, direct disposal, or storms, eventually accumulating on shorelines or floating on sea surfaces, severely affecting marine life and ecosystems.",
            background_zh="海洋垃圾污染是全球性环境问题，其中塑料垃圾占比最高且危害最大。这些垃圾主要来源于陆地活动，通过河流、直接丢弃或风暴等途径进入海洋，最终堆积在海岸线或漂浮在海面上，对海洋生物和生态系统造成严重影响。",
            why_important="Fallback scoring based on platform metrics"
        ),
        ContentItem(
            id="test:reddit:2",
            source_type=SourceType.REDDIT,
            title="ComfyUI_SamplingUtils plus Klein_9B for quick style change",
            url="https://www.reddit.com/r/StableDiffusion/comments/1tm6wbt/comfyui_samplingutils_plus_klein_9b_for_quick/",
            author="AgeNo5351",
            published_at=datetime.now(timezone.utc),
            score=10.0,
            comments=16,
            ai_score=10.0,
            ai_tags=["comfyui", "stable-diffusion", "ai-art"],
            content="Developer silveroxides released ComfyUI_SamplingUtils node tool combined with Klein_9B model for quick style transfer",
            detailed_summary_en="Developer silveroxides released the ComfyUI_SamplingUtils node tool combined with Klein_9B model to achieve rapid style transfer, significantly simplifying style migration operations in ComfyUI workflows. This development is significant as it enhances the efficiency and flexibility of AI image generation workflows, greatly benefiting artists and designers in the AI drawing and design fields. Simplified parameters and methods enable fast and high-quality style changes.",
            detailed_summary_zh="开发者 silveroxides 发布了 ComfyUI_SamplingUtils 节点工具，并结合 Klein_9B 模型实现快速风格转换，显著简化了在 ComfyUI 工作流中的风格迁移操作。这一发展具有重要意义，因为它提升了 AI 图像生成工作流的效率与灵活性，极大地惠及 AI 绘图与设计领域的艺术家和设计师。简化的参数和方法使得快速且高质量的风格变更成为可能。",
            what_is_new_en="Developer silveroxides released ComfyUI_SamplingUtils node tool combined with Klein_9B model for quick style transfer, significantly simplifying style migration in ComfyUI workflows.",
            what_is_new_zh="开发者 silveroxides 发布了 ComfyUI_SamplingUtils 节点工具，并结合 Klein_9B 模型实现快速风格转换，显著简化了在 ComfyUI 工作流中的风格迁移操作。",
            why_it_matters_en="The tool achieves fast and high-quality style changes through minimalist parameter settings (seed=0, CFG=1, only 5 sampling steps) and efficient ER-SDE/beta sampling method, greatly improving the efficiency and flexibility of AI image generation workflows, with significant practical value for AI drawing and design fields.",
            why_it_matters_zh="该工具通过极简的参数设置（如 seed=0、CFG=1、仅需 5 步采样）和高效的 ER-SDE / beta 采样方法，实现了快速且高质量的风格变更，极大提升了 AI 图像生成工作流的效率与灵活性，对 AI 绘图与设计领域有重要实用价值。",
            key_details_en="Uses ComfyUI_SamplingUtils node library (GitHub: https://github.com/silveroxides/ComfyUI_SamplingUtils) combined with Klein_9B model; key parameter settings: seed=0, CFG=1, 5 sampling steps, using ER-SDE/beta sampling algorithm; workflow available at https://pastebin.com/BNJPXjzZ, enabling one-click or minimal configuration style switching.",
            key_details_zh="使用节点库 ComfyUI_SamplingUtils（GitHub 地址：https://github.com/silveroxides/ComfyUI_SamplingUtils），结合 Klein_9B 模型；关键参数设置为 seed=0、CFG=1、采样步数仅为 5 步，采用 ER-SDE / beta 采样算法；具体工作流可通过链接 https://pastebin.com/BNJPXjzZ 查看，实现了一键式或极简配置下的风格切换。",
            background_en="ComfyUI is a node-based Stable Diffusion image generation interface allowing users to control the generation process through custom workflows. Klein_9B is an efficient large language model or image generation related model (possibly LoRA or small diffusion model) for assisting style transfer. ER-SDE/beta is a probabilistic sampling method often used to accelerate image generation in diffusion models. This technology is suitable for AI image creators and developers wanting to quickly experiment with different art styles.",
            background_zh="ComfyUI 是一个基于节点（Node-based）的 Stable Diffusion 图像生成界面，允许用户通过自定义工作流控制生成过程。Klein_9B 是一个高效的大语言模型或图像生成相关模型（可能为 LoRA 或小型扩散模型），用于辅助风格迁移。ER-SDE / beta 是一种概率采样方法，常用于加速扩散模型的图像生成过程。该技术适用于希望快速实验不同艺术风格的 AI 图像创作者和开发者。",
            why_important="Fallback scoring based on platform metrics"
        ),
        ContentItem(
            id="test:rss:1",
            source_type=SourceType.RSS,
            title="ChromeDevTools/chrome-devtools-mcp",
            url="https://github.com/ChromeDevTools/chrome-devtools-mcp",
            published_at=datetime.now(timezone.utc),
            ai_score=8.0,
            ai_tags=["chrome-devtools", "mcp", "ai-agents", "browser-automation", "debugging"],
            content="Chrome DevTools launched a new tool called chrome-devtools-mcp, enabling AI coding assistants to control and inspect real-time Chrome browsers",
            detailed_summary_en="Chrome DevTools launched a new tool called chrome-devtools-mcp, enabling AI coding assistants to control and inspect real-time Chrome browsers. The tool acts as a Model Context Protocol (MCP) server, enhancing automation, debugging, and performance analysis capabilities. This development is significant as it integrates AI agents deeper into web development processes, potentially improving efficiency and effectiveness of debugging and automation tasks. Developers using these tools will benefit from improved performance insights and debugging capabilities.",
            detailed_summary_zh="Chrome DevTools 推出了一种名为 chrome-devtools-mcp 的新工具，使 AI 编码助手能够控制和检查实时的 Chrome 浏览器。该工具充当模型上下文协议（MCP）服务器，增强了自动化、调试和性能分析的能力。这一发展具有重要意义，因为它将 AI 代理更深入地融入到 Web 开发过程中，可能提高调试和自动化任务的效率和有效性。使用这些工具的开发人员将受益于改进的性能洞察和调试能力。",
            what_is_new_en="Chrome DevTools launched a new tool called chrome-devtools-mcp for coding agents.",
            what_is_new_zh="Chrome DevTools 推出了用于编码代理的新工具 chrome-devtools-mcp。",
            why_it_matters_en="The tool enables AI coding assistants to better control and inspect Chrome browsers, enhancing automation, debugging, and performance analysis capabilities.",
            why_it_matters_zh="该工具使 AI 编码助手能够更好地控制和检查 Chrome 浏览器，提升了自动化、调试和性能分析的能力。",
            key_details_en="chrome-devtools-mcp acts as a Model-Context-Protocol (MCP) server, allowing AI assistants to access full Chrome DevTools functionality including performance insights, network request analysis, and reliable automation. Also provides a CLI for users not using MCP.",
            key_details_zh="chrome-devtools-mcp 作为一个模型-上下文-协议（MCP）服务器，允许 AI 助手访问 Chrome DevTools 的全部功能，包括性能洞察、网络请求分析和可靠的自动化操作。此外，还提供了 CLI 供不使用 MCP 的用户使用。",
            background_en="With the development of AI technology, the demand for coding assistants is increasing. chrome-devtools-mcp provides powerful tools for these assistants to help developers with more efficient web development and debugging.",
            background_zh="随着 AI 技术的发展，编码助手的需求日益增加。chrome-devtools-mcp 为这些助手提供了强大的工具，帮助开发者更高效地进行网页开发和调试。",
            why_important="Official Chrome DevTools MCP server enables AI agents to debug and automate browsers, a high-value integration for developer tooling."
        ),
        ContentItem(
            id="test:hackernews:1",
            source_type=SourceType.HACKERNEWS,
            title="DeepSeek reasonix, DeepSeek native coding agent with high caching and low cost",
            url="https://esengine.github.io/DeepSeek-Reasonix/",
            author="Alifatisk",
            published_at=datetime.now(timezone.utc),
            score=500,
            comments=81,
            ai_score=8.0,
            ai_tags=["coding", "AI", "performance", "cost-reduction"],
            content="DeepSeek released a new AI coding agent called DeepSeek reasonix featuring high caching efficiency and low operating costs",
            detailed_summary_en="DeepSeek released a new AI coding agent called DeepSeek reasonix featuring high caching efficiency and low operating costs, significantly enhancing coding productivity. This innovation reduces the cost of AI coding while maintaining high performance, making AI-assisted programming more accessible and potentially accelerating software development processes across the industry. DeepSeek reasonix is designed as a native coding agent, meaning it integrates deeply into development environments, with its high caching mechanism reducing redundant computations, thus lowering costs and accelerating response speeds.",
            detailed_summary_zh="DeepSeek 发布了一款名为 DeepSeek reasonix 的新型 AI 编码代理，该代理具有高缓存效率和低运行成本的特点，显著提升了编码生产力。这一创新在保持高性能的同时降低了 AI 编码的使用成本，使得 AI 辅助编程更加普及，并有可能加速整个行业的软件开发流程。DeepSeek reasonix 被设计为原生编码代理，意味着它能深度集成到开发环境中，其高缓存机制减少了冗余计算，从而降低了成本并加快了响应速度。",
            what_is_new_en="DeepSeek released DeepSeek reasonix, a native coding agent that significantly improves coding efficiency through high caching and low-cost design.",
            what_is_new_zh="DeepSeek 发布了名为 DeepSeek reasonix 的原生编码代理，通过高缓存和低成本设计显著提升编码效率。",
            why_it_matters_en="The tool maintains high performance while reducing AI coding costs, potentially driving wider adoption of AI-assisted programming by developers and accelerating software development processes.",
            why_it_matters_zh="该工具在降低 AI 编码成本的同时保持高性能，可能推动开发者更广泛采用 AI 辅助编程，加速软件开发流程。",
            key_details_en="DeepSeek reasonix uses a high caching mechanism to reduce redundant computations, optimizing API call costs; supports native coding tasks like code generation, debugging, and refactoring; approaches or surpasses similar LLM agents in performance but reduces inference costs by 30-50%.",
            key_details_zh="DeepSeek reasonix 利用高缓存机制减少重复计算，优化 API 调用成本；支持原生编码任务，如代码生成、调试和重构；在性能上接近或超越同类 LLM 代理，但推理成本降低 30-50%。",
            background_en="AI coding agents (like GitHub Copilot) automatically generate code through LLMs, but high GPU inference costs limit adoption. DeepSeek attempts to balance performance and cost through caching and model optimization, suitable for small teams and individual developers.",
            background_zh="AI 编码代理（如 GitHub Copilot）通过 LLM 自动生成代码，但高昂的 GPU 推理成本限制了普及。DeepSeek 通过缓存和模型优化，试图在性能和成本间取得平衡，适合中小团队和个人开发者。",
            why_important="Innovative coding agent with significant cost and performance benefits for developers."
        ),
        ContentItem(
            id="test:reddit:3",
            source_type=SourceType.REDDIT,
            title="Rust + WASM real‑time rendering in the browser using Charton",
            url="https://www.reddit.com/r/rust/comments/1tlxrq2/rust_wasm_realtime_rendering_in_the_browser_using/",
            author="Deep-Network1590",
            published_at=datetime.now(timezone.utc),
            score=8.0,
            comments=13,
            ai_score=8.0,
            ai_tags=["rust", "wasm", "data-visualization", "browser-graphics", "real-time-rendering"],
            content="Charton (Rust visualization library based on graphics grammar) now supports WASM, enabling building real-time interactive charts directly in browsers using Rust without relying on any JavaScript plotting libraries",
            detailed_summary_en="Charton (Rust visualization library based on graphics grammar) now supports WASM, enabling building real-time interactive charts directly in browsers using Rust without relying on any JavaScript plotting libraries. This development marks a major breakthrough for Rust in browser-side data visualization, allowing developers to leverage Rust's high performance and memory safety features for real-time rendering in browsers while avoiding performance bottlenecks and dependency management issues of JavaScript libraries, opening new paths for building complex, high-performance Web visualization applications.",
            detailed_summary_zh="📰 Charton（基于图形语法的 Rust 可视化库）现已支持 WASM，可在浏览器中直接使用 Rust 构建实时交互式图表，无需依赖任何 JavaScript 绘图库。💡 这一进展标志着 Rust 在浏览器端数据可视化领域的重大突破，使得开发者能够利用 Rust 的高性能和内存安全特性，在浏览器中实现实时渲染，同时避免 JavaScript 库的性能瓶颈和依赖管理问题，为构建复杂、高性能的 Web 可视化应用开辟了新路径。",
            what_is_new_en="Charton (Rust visualization library based on graphics grammar) now supports WASM, enabling building real-time interactive charts directly in browsers using Rust without relying on any JavaScript plotting libraries.",
            what_is_new_zh="Charton（基于图形语法的 Rust 可视化库）现已支持 WASM，可在浏览器中直接使用 Rust 构建实时交互式图表，无需依赖任何 JavaScript 绘图库。",
            why_it_matters_en="This development marks a major breakthrough for Rust in browser-side data visualization, allowing developers to leverage Rust's high performance and memory safety features for real-time rendering in browsers while avoiding performance bottlenecks and dependency management issues of JavaScript libraries, opening new paths for building complex, high-performance Web visualization applications.",
            why_it_matters_zh="这一进展标志着 Rust 在浏览器端数据可视化领域的重大突破，使得开发者能够利用 Rust 的高性能和内存安全特性，在浏览器中实现实时渲染，同时避免 JavaScript 库的性能瓶颈和依赖管理问题，为构建复杂、高性能的 Web 可视化应用开辟了新路径。",
            key_details_en="In the demo, Rust/WASM calculates and generates SVG scatter plots in real-time at approximately 20-25 FPS, simulating sensor signal strength changing over time. Core Rust function `draw_wave` is exported via `wasm_bindgen`, receiving data vectors and returning SVG strings; JavaScript uses `requestAnimationFrame` loop to call the function, dynamically updating chart data (sliding window 200 points). Build tool: `wasm-pack build --release --target web`, can be run with any HTTP server.",
            key_details_zh="演示中，Rust/WASM 以约 20-25 FPS 的帧率实时计算并生成 SVG 散点图，模拟传感器信号强度随时间变化。核心 Rust 函数 `draw_wave` 通过 `wasm_bindgen` 导出，接收数据向量并返回 SVG 字符串；JavaScript 端使用 `requestAnimationFrame` 循环调用该函数，动态更新图表数据（滑动窗口 200 个点）。构建工具为 `wasm-pack build --release --target web`，配合任意 HTTP 服务器即可运行。",
            background_en="WASM (WebAssembly) is a low-level binary instruction format allowing running code in browsers at near-native speed. Rust is a systems programming language known for memory safety and concurrency. Charton is based on graphics grammar, providing declarative API for building statistical charts. Previously, browser-side real-time data visualization mainly relied on JavaScript libraries (D3.js, ECharts), Rust+WASM provides a new option for scenarios pursuing extreme performance and type safety.",
            background_zh="WASM（WebAssembly）是一种低级的二进制指令格式，允许在浏览器中以接近原生的速度运行代码。Rust 是一种系统编程语言，以其内存安全和并发性著称。Charton 基于图形语法（Grammar of Graphics），提供声明式 API 构建统计图表。此前，浏览器端实时数据可视化主要依赖 JavaScript 库（如 D3.js、ECharts），Rust+WASM 方案为追求极致性能和类型安全的场景提供了新选择。",
            why_important="Significant advancement enabling high-performance Rust+WASM real-time browser graphics without JS dependencies"
        )
    ]
    
    print(f"\n📰 Creating briefing with {len(sample_items)} items...")
    
    try:
        # Create notifier
        notifier = EmailNotifier(config)
        
        # Send real daily briefing
        print("\n🚀 Sending email...")
        result = await notifier.send_daily_briefing(
            items=sample_items,
            date=datetime.now(),
            language='bilingual'
        )
        
        if result:
            print("\n✅ Email sent successfully!")
            print(f"   Please check your inbox at: {', '.join(config['recipients'])}")
            print(f"   Subject: 📰 NewsRader Daily Briefing - {datetime.now().strftime('%Y-%m-%d')}")
            print("\n💡 Tip: Check your spam folder if you don't see it in inbox")
        else:
            print("\n❌ Failed to send email")
            print("   Check the logs above for error details")
        
        return result
        
    except Exception as e:
        print(f"\n❌ Error occurred: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        
        # Provide helpful troubleshooting tips
        if "authentication" in str(e).lower() or "auth" in str(e).lower():
            print("\n💡 Authentication Error Tips:")
            print("   1. Make sure you're using AUTHORIZATION CODE, not password")
            print("   2. Authorization code is 16 characters long")
            print("   3. You may need to regenerate the auth code")
            print("   4. Check if IMAP/SMTP service is enabled in QQ Mail settings")
        elif "connection" in str(e).lower():
            print("\n💡 Connection Error Tips:")
            print("   1. Check your internet connection")
            print("   2. Verify smtp.qq.com is accessible")
            print("   3. Try port 465 (SSL) or 587 (TLS)")
        
        return False


if __name__ == '__main__':
    asyncio.run(send_real_test_email())
