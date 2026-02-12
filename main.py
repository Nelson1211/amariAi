import asyncio
import json
import random
import sqlite3

class Item:
    def __init__(self, htsno: str, indent: int, description: str, superior: bool, units: list[str], general: str, special: str, other: str, footnotes: list[dict], quotaQuantity: float, additionalDuties: str, addiitionalDuties: str):
        self.htsno = htsno
        self.indent = indent
        self.description = description
        self.superior = superior
        self.units = ','.join(units)
        self.general = general
        self.special = special
        self.other = other
        self.footnotes = json.dumps(footnotes) if footnotes else ''
        self.quotaQuantity = quotaQuantity
        self.additionalDuties = additionalDuties
        self.addiitionalDuties = addiitionalDuties
        self.parent_id = ''

    def set_parent_id(self, parent_id: str):
        self.parent_id = parent_id

class Producer:
    async def producer(queue: asyncio.Queue) -> None:
        """
        Generates work items and puts them in the queue.
        Simulates variable production rates with random delays.
        """
        file_reader = FileReader('hts_data_2025.json')
        await Producer.process_file_contents(file_reader.read_file(), queue)

    async def process_file_contents(contents: list[dict], queue: asyncio.Queue) -> None:
        """
        Processes the file contents.
        """
        curr_parent_id = ''
        items = []
        for item in contents:
            item = Item(**item)
            item.set_parent_id(curr_parent_id)
            if curr_parent_id == '':
                curr_parent_id = item.htsno[:4]
            if item.htsno != '' and item.htsno[:4] != curr_parent_id[:4]:
                await queue.put(items)
                curr_parent_id = item.htsno[:4]
                print(f"Producer added: {curr_parent_id}")
                items = []
            items.append(item)
        await queue.put(items)
        print(f"Producer added: {curr_parent_id}")


class Consumer:
    async def consumer(queue: asyncio.Queue, database_writer) -> None:
        """
        Processes work items from the queue.
        Runs until it receives a None sentinel value.
        """
        while True:
            # Get an item from the queue - waits if queue is empty
            items = await queue.get()

            # Check for shutdown signal
            for item in items:
                if item is None:
                    queue.task_done()
                    print(f"Consumer shutting down")
                    break
                # Process the item
                print(f"Consumer processing: {item.htsno}")
                database_writer.write_item(item)
                await asyncio.sleep(random.uniform(0.2, 0.6))  # Simulate work
                print(f"Consumer processed: {item.htsno}")

            # Mark the task as complete
            queue.task_done()

class FileReader:
    def __init__(self, file_path: str):
        self.file_path = file_path
        
    def read_file(self) -> list[dict]:
        """
        Reads a JSON file and returns a list of dictionaries.
        """
        with open(self.file_path, 'r') as file:
            return json.load(file)
    
class DatabaseWriter:
    def __init__(self):
        self.connection = sqlite3.connect('items.db')
        self.cursor = self.connection.cursor()
        self.cursor.execute('CREATE TABLE IF NOT EXISTS items (htsno TEXT, indent TEXT, description TEXT, superior TEXT, units TEXT, general TEXT, special TEXT, other TEXT, footnotes TEXT, quotaQuantity TEXT, additionalDuties TEXT, addiitionalDuties TEXT, parent_id TEXT)')
        
    def write_item(self, item: Item) -> None:
        self.cursor.execute('INSERT INTO items (htsno, indent, description, superior, units, general, special, other, footnotes, quotaQuantity, additionalDuties, addiitionalDuties, parent_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (item.htsno, item.indent, item.description, item.superior, item.units, item.general, item.special, item.other, item.footnotes, item.quotaQuantity, item.additionalDuties, item.addiitionalDuties, item.parent_id))
        self.connection.commit()
    

async def main():
    database_writer = DatabaseWriter()
    queue: asyncio.Queue = asyncio.Queue(maxsize=10)
    # Start producers and consumers
    producers = [asyncio.create_task(Producer.producer(queue))]
    consumers = [asyncio.create_task(Consumer.consumer(queue, database_writer))]

    # Wait for all producers to finish
    await asyncio.gather(*producers)

    # Send shutdown signals to consumers
    for _ in consumers:
        await queue.put(None)

    # Wait for all items to be processed
    await queue.join()

    # Wait for consumers to finish
    await asyncio.gather(*consumers)

    print("All work completed")

if __name__ == "__main__":
    asyncio.run(main())