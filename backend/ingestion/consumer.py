"""
Kafka consumer service - Main entry point for ingestion service.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common import KafkaConsumerClient, get_logger
from processor import EventProcessor

logger = get_logger(__name__)


def main():
    """
    Main consumer loop.
    """
    logger.info("Starting Ingestion Service...")

    # Initialize processor
    processor = EventProcessor()

    # Initialize Kafka consumer
    consumer = KafkaConsumerClient()

    # Start consuming events
    logger.info("Ready to process events")
    consumer.consume(handler=processor.process)


if __name__ == "__main__":
    main()
