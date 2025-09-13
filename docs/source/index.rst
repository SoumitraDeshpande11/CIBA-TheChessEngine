Welcome to CIBA Chess Engine Documentation
=====================================

CIBA (Chess Intelligence Based on AI) is a high-performance chess engine that combines classical chess algorithms with modern neural network approaches.

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   getting_started
   architecture
   engine_components
   neural_network
   training
   performance
   api_reference
   contributing
   changelog

Quick Start
----------

Installation
^^^^^^^^^^^

.. code-block:: bash

   pip install -r requirements.txt
   python setup.py install

Basic Usage
^^^^^^^^^^

.. code-block:: python

   from ciba_engine import CIBAEngine
   
   engine = CIBAEngine()
   best_move = engine.get_best_move("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
   print(f"Best move: {best_move}")

Features
--------

* Hybrid classical/neural network architecture
* Advanced search techniques with alpha-beta pruning
* NNUE (Efficiently Updatable Neural Network) evaluation
* Distributed training capabilities
* UCI protocol support
* Built-in tournament mode
* Comprehensive testing framework
* Performance profiling and optimization

Components
---------

.. grid:: 2

    .. grid-item-card:: Core Engine
        :link: engine_components
        
        Move generation, search algorithms, and position evaluation.

    .. grid-item-card:: Neural Network
        :link: neural_network
        
        NNUE architecture and training infrastructure.

    .. grid-item-card:: Training System
        :link: training
        
        Supervised and reinforcement learning pipelines.

    .. grid-item-card:: Analysis Tools
        :link: analysis
        
        Game analysis and performance profiling.

Indices and Tables
-----------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search` 